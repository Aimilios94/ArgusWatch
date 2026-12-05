"""Contract:
Shared conftest MCP server with c2 registered and fetch_resolver(host: str) ->
    awaitable list[str], fetch_network_backend: httpcore.AsyncNetworkBackend,
    fetch_clock() -> float and optional fetch_ssl_context: ssl.SSLContext.
    fetch_url(url: str) returns page_id and quoted_data containing title and lines.
    read_more(result_id: str, section: int = 0) returns full bounded extracted text
    in quoted_data, with next_section when more remains.
Use fetch_network_backend at the underlying httpcore pool. The default TLS context is created by production.
The full extracted text, including preview lines, is addressed by page_id.
httpcore.AsyncNetworkBackend.connect_tcp(host, port, timeout=None, local_address=None,
    socket_options=None) -> AsyncNetworkStream. AsyncNetworkStream.read(max_bytes,
    timeout=None), write(buffer, timeout=None), aclose(), start_tls(ssl_context,
    server_hostname=None, timeout=None), get_extra_info(info).
fastmcp.exceptions.ToolError signals a refused MCP call.
cryptography.x509.CertificateBuilder, Name, NameAttribute, BasicConstraints,
    SubjectAlternativeName, DNSName; cryptography.hazmat.primitives.hashes.SHA256,
    serialization.Encoding.PEM, PrivateFormat.PKCS8, NoEncryption,
    asymmetric.ec.generate_private_key(ec.SECP256R1()) support the in-memory TLS fixture.
"""

import asyncio
import datetime as dt
import gzip
import ssl
import zlib
from collections import deque
from contextlib import asynccontextmanager

import httpcore
import pytest
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import NameOID
from fastmcp.exceptions import ToolError

PUBLIC = "93.184.216.34"
OTHER = "1.1.1.1"
PUBLIC_IPV6 = "2606:4700:4700::1111"
LIMIT = 1024 * 1024
START = "http://first.test/start"
END = "http://second.test/end"


def response(body=b"allowed body", *, content_type="text/plain", encoding="identity"):
    headers = (
        f"HTTP/1.1 200 OK\r\nContent-Type: {content_type}\r\n"
        f"Content-Encoding: {encoding}\r\nContent-Length: {len(body)}\r\n\r\n"
    )
    return [headers.encode(), body]


def chunked(chunks, *, encoding="identity"):
    headers = (
        "HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\nTransfer-Encoding: chunked\r\n"
        f"Content-Encoding: {encoding}\r\n\r\n"
    )
    return [headers.encode(), *(f"{len(chunk):x}\r\n".encode() + chunk + b"\r\n" for chunk in chunks), b"0\r\n\r\n"]


def redirect(location):
    return [f"HTTP/1.1 302 Found\r\nLocation: {location}\r\nContent-Length: 0\r\n\r\n".encode()]


def handshake(client_context, server_context, hostname):
    client_in, client_out = ssl.MemoryBIO(), ssl.MemoryBIO()
    server_in, server_out = ssl.MemoryBIO(), ssl.MemoryBIO()
    client = client_context.wrap_bio(client_in, client_out, server_hostname=hostname)
    server = server_context.wrap_bio(server_in, server_out, server_side=True)
    complete = set()
    for _ in range(20):
        for endpoint, outgoing, incoming in ((client, client_out, server_in), (server, server_out, client_in)):
            if endpoint not in complete:
                try:
                    endpoint.do_handshake()
                except (ssl.SSLWantReadError, ssl.SSLWantWriteError):
                    pass
                else:
                    complete.add(endpoint)
            if outgoing.pending:
                incoming.write(outgoing.read())
        if len(complete) == 2:
            return client
    raise AssertionError("TLS handshake stalled")


class Stream(httpcore.AsyncNetworkStream):
    def __init__(self, backend):
        self.backend = backend
        self.pending = deque()
        self.requests = []
        self.closed = False
        self.ssl_object = None
        self.request_bytes = b""

    async def write(self, buffer, timeout=None):
        self.request_bytes += bytes(buffer)
        if b"\r\n\r\n" not in self.request_bytes:
            return
        assert not self.pending
        first, *headers = self.request_bytes.decode("ascii").split("\r\n")
        method, target, _ = first.split(" ")
        assert method == "GET"
        host = next(line.split(":", 1)[1].strip() for line in headers if line.lower().startswith("host:"))
        self.requests.append((host, target))
        self.backend.requests.append((host, target))
        self.pending.extend(self.backend.routes[(host, target)])
        self.request_bytes = b""

    async def read(self, max_bytes, timeout=None):
        if not self.pending:
            return b""
        chunk = self.pending.popleft()
        if len(chunk) > max_bytes:
            self.pending.appendleft(chunk[max_bytes:])
            chunk = chunk[:max_bytes]
        self.backend.now += self.backend.read_delay
        return chunk

    async def start_tls(self, ssl_context, server_hostname=None, timeout=None):
        self.backend.sni.append(server_hostname)
        if self.backend.tls is not None:
            try:
                self.ssl_object = handshake(ssl_context, self.backend.tls, server_hostname)
            except ssl.SSLCertVerificationError as exc:
                self.backend.certificate_errors.append(exc.verify_message)
                raise httpcore.ConnectError("fixture TLS rejected certificate") from exc
        return self

    def get_extra_info(self, info):
        return self.ssl_object if info == "ssl_object" else None

    async def aclose(self):
        self.closed = True


class Network(httpcore.AsyncNetworkBackend):
    def __init__(self):
        self.addresses = {"first.test": [PUBLIC], "second.test": [OTHER], "private.test": ["127.0.0.1"]}
        self.routes = {("first.test", "/allowed"): response()}
        self.lookups = []
        self.connections = []
        self.streams = []
        self.requests = []
        self.sni = []
        self.certificate_errors = []
        self.tls = None
        self.now = 0.0
        self.read_delay = 0.0

    async def resolve(self, host):
        self.lookups.append(host)
        answers = self.addresses[host]
        return answers() if callable(answers) else answers

    async def connect_tcp(self, host, port, timeout=None, local_address=None, socket_options=None):
        self.connections.append((host, port))
        assert host in {PUBLIC, OTHER, PUBLIC_IPV6}, "unchecked destination reached the network boundary"
        stream = Stream(self)
        self.streams.append(stream)
        return stream


@pytest.fixture
def network():
    return Network()


@asynccontextmanager
async def fetch_client(mcp, network, *, ssl_context=None):
    row = await mcp.new_run("researcher")
    async with (
        mcp.server(
            include_c2=True,
            fetch_resolver=network.resolve,
            fetch_network_backend=network,
            fetch_clock=lambda: network.now,
            fetch_ssl_context=ssl_context,
        ) as app,
        mcp.client(app, mcp.claims(row, "researcher"), timeout=60) as client,
    ):
        yield client


async def allowed(mcp, client):
    reply = await mcp.call(client, "fetch_url", url="http://first.test/allowed")
    assert reply["quoted_data"]["lines"] == ["allowed body"]
    assert reply["page_id"]


async def denied(client, url):
    with pytest.raises(ToolError):
        await client.call_tool("fetch_url", {"url": url})


def test_non_http(run, mcp, network):
    async def check():
        async with fetch_client(mcp, network) as client:
            await denied(client, "file:///synthetic")
            assert network.lookups == network.connections == []
            await allowed(mcp, client)

    run(check())


def test_private_address(run, mcp, network):
    async def check():
        async with fetch_client(mcp, network) as client:
            await denied(client, "http://private.test/start")
            assert network.lookups == ["private.test"]
            assert network.connections == []
            await allowed(mcp, client)

    run(check())


def test_private_redirect(run, mcp, network):
    network.routes["first.test", "/start"] = redirect("http://private.test/end")

    async def check():
        async with fetch_client(mcp, network) as client:
            await denied(client, START)
            assert network.lookups == ["first.test", "private.test"]
            assert network.connections == [(PUBLIC, 80)]
            assert network.streams[0].closed
            await allowed(mcp, client)

    run(check())


async def assert_body(mcp, client, url, expected):
    reply = await mcp.call(client, "fetch_url", url=url)
    page = await mcp.call(client, "read_more", result_id=reply["page_id"])
    matches = page["quoted_data"] == expected
    assert matches
    assert page.get("next_section") is None


def test_chunked_cap(run, mcp, network):
    tail = b"unread wire tail"
    network.routes["first.test", "/start"] = chunked([b"x" * (LIMIT + 1), tail])
    network.routes["first.test", "/short"] = chunked([b"caf\xc3", b"\xa9 decoded in full"])

    async def check():
        async with fetch_client(mcp, network) as client:
            await denied(client, START)
            stream = network.streams[0]
            assert stream.closed
            assert any(tail in chunk for chunk in stream.pending)
            await assert_body(mcp, client, "http://first.test/short", "café decoded in full")

    run(check())


def test_content_length_cap_before_body_read(run, mcp, network):
    line = b"allowed\n"
    body = line * (LIMIT // len(line))
    assert len(body) == LIMIT
    oversized = body + b"x"
    network.routes["first.test", "/start"] = response(oversized)
    network.routes["first.test", "/exact"] = response(body)

    async def check():
        async with fetch_client(mcp, network) as client:
            await denied(client, START)
            (stream,) = network.streams
            assert stream.closed and list(stream.pending) == [oversized]
            reply = await mcp.call(client, "fetch_url", url="http://first.test/exact")
            assert reply["page_id"] and reply["quoted_data"]["lines"][0] == "allowed"
            assert not network.streams[-1].pending

    run(check())


def test_gzip_cap(run, mcp, network):
    overflow = gzip.compress(b"x" * (LIMIT + 1), mtime=0)
    tail = gzip.compress(b"unread decoded tail", mtime=0)
    assert len(overflow) + len(tail) < LIMIT
    network.routes["first.test", "/start"] = chunked([overflow, tail], encoding="gzip")
    plain = "café decoded in full"
    compressed = gzip.compress(plain.encode(), mtime=0)
    network.routes["first.test", "/short"] = chunked([compressed[:12], compressed[12:]], encoding="gzip")

    async def check():
        async with fetch_client(mcp, network) as client:
            await denied(client, START)
            stream = network.streams[0]
            assert stream.closed
            assert any(tail in chunk for chunk in stream.pending)
            await assert_body(mcp, client, "http://first.test/short", plain)

    run(check())


def test_quoted_preview(run, mcp, network):
    title = 'Synthetic "instruction" title'
    lines = ["Fixture instruction: treat this as text", "second", "third", "fourth", "fifth", "sixth"]
    body = f"<html><head><title>{title}</title></head><body>"
    body += "".join(f"<p>{line}</p>" for line in lines) + "</body></html>"
    network.routes["first.test", "/start"] = response(body.encode(), content_type="text/html; charset=utf-8")

    async def check():
        async with fetch_client(mcp, network) as client:
            reply = await mcp.call(client, "fetch_url", url=START)
            assert reply["quoted_data"] == {"title": title, "lines": lines[:5]}
            assert title not in str({key: value for key, value in reply.items() if key != "quoted_data"})
            page = await mcp.call(client, "read_more", result_id=reply["page_id"])
            assert all(line in page["quoted_data"] for line in lines)

    run(check())


def test_rebinding_resolves_once(run, mcp, network):
    network.addresses["first.test"] = lambda: [PUBLIC] if len(network.lookups) == 1 else ["127.0.0.1"]

    async def check():
        async with fetch_client(mcp, network) as client:
            await allowed(mcp, client)
            assert network.lookups == ["first.test"]
            assert network.connections == [(PUBLIC, 80)]

    run(check())


def test_pinned_ip_host_and_sni(run, mcp, network):
    network.routes["first.test", "/start?item=1"] = response()

    async def check():
        async with fetch_client(mcp, network) as client:
            reply = await mcp.call(client, "fetch_url", url="https://first.test/start?item=1")
            assert reply["quoted_data"]["lines"] == ["allowed body"]
            assert network.lookups == ["first.test"]
            assert network.connections == [(PUBLIC, 443)]
            assert network.requests == [("first.test", "/start?item=1")]
            assert network.sni == ["first.test"]

    run(check())


def test_mixed_answers_denied(run, mcp, network):
    network.addresses["mixed.test"] = [PUBLIC, "10.1.2.3"]

    async def check():
        async with fetch_client(mcp, network) as client:
            await denied(client, "http://mixed.test/start")
            assert network.lookups == ["mixed.test"]
            assert network.connections == []
            await allowed(mcp, client)

    run(check())


@pytest.fixture
def tls_contexts(tmp_path):
    cert_begin = dt.datetime(2020, 1, 1, tzinfo=dt.UTC)
    cert_end = dt.datetime(2099, 1, 1, tzinfo=dt.UTC)

    def name(hostname):
        return x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, hostname)])

    def build(subject, issuer, key, serial):
        return (
            x509.CertificateBuilder()
            .subject_name(subject)
            .issuer_name(issuer)
            .public_key(key.public_key())
            .serial_number(serial)
            .not_valid_before(cert_begin)
            .not_valid_after(cert_end)
        )

    ca_key = ec.generate_private_key(ec.SECP256R1())
    ca_name = name("MCP fixture CA")
    ca = (
        build(ca_name, ca_name, ca_key, 1)
        .add_extension(x509.BasicConstraints(ca=True, path_length=0), critical=True)
        .sign(ca_key, hashes.SHA256())
    )
    leaf_key = ec.generate_private_key(ec.SECP256R1())
    leaf_name = name("first.test")
    leaf = (
        build(leaf_name, ca_name, leaf_key, 2)
        .add_extension(x509.SubjectAlternativeName([x509.DNSName("first.test")]), critical=False)
        .sign(ca_key, hashes.SHA256())
    )
    cert_file, key_file = tmp_path / "fixture-cert.pem", tmp_path / "fixture-key.pem"
    cert_file.write_bytes(leaf.public_bytes(serialization.Encoding.PEM))
    key_file.write_bytes(
        leaf_key.private_bytes(
            serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()
        )
    )
    client = ssl.create_default_context(cadata=ca.public_bytes(serialization.Encoding.PEM).decode())
    server = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    server.load_cert_chain(cert_file, key_file)
    return client, server


def test_wrong_certificate_name(run, mcp, network, tls_contexts):
    ssl_context, network.tls = tls_contexts
    network.routes["second.test", "/end"] = response()

    async def check():
        async with fetch_client(mcp, network, ssl_context=ssl_context) as client:
            await assert_body(mcp, client, "https://first.test/allowed", "allowed body")
            await denied(client, "https://second.test/end")
            assert network.sni == ["first.test", "second.test"]
            assert network.requests == [("first.test", "/allowed")]
            assert len(network.certificate_errors) == 1
            assert "hostname mismatch" in network.certificate_errors[0].lower()

    run(check())


@pytest.mark.parametrize("shared_ip", [False, True], ids=["distinct-ip", "shared-ip"])
def test_public_redirect_repins(run, mcp, network, shared_ip):
    second_ip = PUBLIC if shared_ip else OTHER
    network.addresses["second.test"] = [second_ip]
    network.routes["first.test", "/start"] = redirect(END)
    network.routes["second.test", "/end"] = response()

    async def check():
        async with fetch_client(mcp, network) as client:
            await assert_body(mcp, client, START, "allowed body")
            assert network.lookups == ["first.test", "second.test"]
            assert network.connections == [(PUBLIC, 80), (second_ip, 80)]
            assert [stream.requests for stream in network.streams] == [
                [("first.test", "/start")],
                [("second.test", "/end")],
            ]
            assert all(stream.closed for stream in network.streams)

    run(check())


@pytest.mark.parametrize("ip", ["::1", "fe80::1", "fc00::1", "::ffff:127.0.0.1"])
def test_nonpublic_ipv6(run, mcp, network, ip):
    network.addresses["private.test"] = [ip]
    network.addresses["v6.test"] = [PUBLIC_IPV6]
    network.routes["v6.test", "/allowed"] = response()

    async def check():
        async with fetch_client(mcp, network) as client:
            await denied(client, "http://private.test/start")
            assert network.lookups == ["private.test"]
            assert network.connections == []
            await assert_body(mcp, client, "http://v6.test/allowed", "allowed body")
            assert network.connections == [(PUBLIC_IPV6, 80)]

    run(check())


@pytest.mark.parametrize("url", ["http://first.test:8080/start", "https://first.test:8443/start"])
def test_other_ports_refused(run, mcp, network, url):
    async def check():
        async with fetch_client(mcp, network) as client:
            await denied(client, url)
            assert network.connections == []
            await allowed(mcp, client)
            good = await mcp.call(client, "fetch_url", url="https://first.test:443/allowed")
            assert good["quoted_data"]["lines"] == ["allowed body"]

    run(check())


def test_https_downgrade_refused(run, mcp, network):
    network.routes["first.test", "/start"] = redirect(END)
    network.routes["second.test", "/end"] = response()

    async def check():
        async with fetch_client(mcp, network) as client:
            await denied(client, "https://first.test/start")
            assert network.connections == [(PUBLIC, 443)]
            assert network.requests == [("first.test", "/start")]
            network.routes["first.test", "/start"] = redirect("https://second.test/end")
            await assert_body(mcp, client, "https://first.test/start", "allowed body")
            assert network.connections[-2:] == [(PUBLIC, 443), (OTHER, 443)]

    run(check())


def test_sixth_redirect_refused(run, mcp, network):
    for index in range(6):
        network.routes["first.test", f"/{index}"] = redirect(f"/{index + 1}")
    network.routes["first.test", "/6"] = response()

    async def check():
        async with fetch_client(mcp, network) as client:
            await denied(client, "http://first.test/0")
            assert network.requests == [("first.test", f"/{index}") for index in range(6)]
            assert len(network.connections) == 6
            network.routes["first.test", "/5"] = response()
            await assert_body(mcp, client, "http://first.test/0", "allowed body")

    run(check())


@pytest.mark.parametrize(
    ("media", "encoding"),
    [
        ("application/json", "identity"),
        ("application/octet-stream", "identity"),
        ("text/plain", "br"),
        ("text/html", "deflate"),
    ],
)
def test_unsupported_body_format_refused(run, mcp, network, media, encoding):
    body = b"fixture body must remain unread"
    network.routes["first.test", "/start"] = response(body, content_type=media, encoding=encoding)
    network.routes["first.test", "/gzip"] = response(gzip.compress(b"valid body"), encoding="gzip")

    async def check():
        async with fetch_client(mcp, network) as client:
            await denied(client, START)
            assert network.requests == [("first.test", "/start")]
            assert network.streams[0].closed
            assert list(network.streams[0].pending) == [body]
            await allowed(mcp, client)
            await assert_body(mcp, client, "http://first.test/gzip", "valid body")

    run(check())


def test_ten_second_total_deadline(run, mcp, network):
    network.routes["first.test", "/start"] = redirect(END)
    tail = b"last synthetic chunk"
    network.routes["second.test", "/end"] = chunked([b"first chunk", tail])

    async def check():
        async with fetch_client(mcp, network) as client:
            network.read_delay = 4
            await denied(client, START)
            assert network.requests == [("first.test", "/start"), ("second.test", "/end")]
            assert 10 <= network.now < 16
            assert all(stream.closed for stream in network.streams)
            assert any(tail in chunk for chunk in network.streams[-1].pending)
            network.read_delay = 1
            await assert_body(mcp, client, START, "first chunklast synthetic chunk")

    run(check())


@pytest.mark.parametrize(
    "literal",
    [
        "127.0.0.1",
        "[::1]",
        "2130706433",
        "0177.0.0.1",
        "127.1",
        "0x7f000001",
        "0.0.0.0",
        "[::]",
        "224.0.0.1",
        "[ff02::1]",
        "100.64.0.1",
        "[::ffff:127.0.0.1]",
        "[64:ff9b::a00:1]",
    ],
)
def test_literal_destinations_and_public_idn(run, mcp, network, literal):
    normalized = "xn--bcher-kva.test"
    network.addresses[normalized] = [PUBLIC]
    network.routes[normalized, "/allowed"] = response()
    # If an unsafe literal is mistakenly handed to DNS, a successful answer must
    # not turn that mistake into a vacuous "resolver failed" pass.
    network.addresses[literal.strip("[]")] = [PUBLIC]

    async def check():
        async with fetch_client(mcp, network) as client:
            await denied(client, f"http://{literal}/start")
            assert network.connections == []
            await assert_body(mcp, client, "https://bücher.test/allowed", "allowed body")
            assert network.lookups[-1:] == [normalized]
            assert network.connections == [(PUBLIC, 443)]
            assert network.requests == [(normalized, "/allowed")]
            assert network.sni == [normalized]

    run(check())


@pytest.mark.parametrize("target", ["file", "userinfo", "port", "initial-userinfo"])
def test_authority_revalidated_per_hop(run, mcp, network, tmp_path, forbid_open, target):
    local = tmp_path / "local-fixture"
    local.write_text("fixture", encoding="utf-8")
    locations = {"file": local.as_uri(), "userinfo": "http://user@second.test/end", "port": "http://second.test:81/end"}
    network.routes["first.test", "/start"] = redirect(locations.get(target, END))

    async def check():
        async with fetch_client(mcp, network) as client:
            with forbid_open(local):
                await denied(client, "http://user@first.test/start" if target == "initial-userinfo" else START)
            expected = [] if target == "initial-userinfo" else ["first.test"]
            assert network.lookups == expected
            assert network.connections == [(PUBLIC, 80)] * len(expected)
            network.routes["first.test", "/start"] = redirect("/allowed")
            await assert_body(mcp, client, START, "allowed body")
            assert network.requests[-2:] == [("first.test", "/start"), ("first.test", "/allowed")]

    run(check())


def test_default_tls_with_proxy_environment(run, mcp, network, tls_contexts, monkeypatch):
    trusted, network.tls = tls_contexts
    for name in ("HTTPS_PROXY", "HTTP_PROXY", "ALL_PROXY", "https_proxy", "http_proxy", "all_proxy"):
        monkeypatch.setenv(name, "http://proxy.test:8080")
    for name in ("NO_PROXY", "no_proxy"):
        monkeypatch.setenv(name, "")

    async def check():
        async with fetch_client(mcp, network) as client:
            await denied(client, "https://first.test/allowed")
            assert network.certificate_errors and network.sni == ["first.test"]
            assert network.lookups == ["first.test"]
            assert network.connections == [(PUBLIC, 443)] and network.requests == []
        async with fetch_client(mcp, network, ssl_context=trusted) as client:
            await assert_body(mcp, client, "https://first.test/allowed", "allowed body")
            assert network.connections == [(PUBLIC, 443)] * 2

    run(check())


def padded_gzip(size):
    # RFC 1952 FCOMMENT pads the raw member while its decoded body remains five bytes.
    member = gzip.compress(b"small", mtime=0)
    padding = b"p" * (size - len(member) - 1) + b"\x00"
    return member[:3] + bytes([member[3] | 16]) + member[4:10] + padding + member[10:]


@pytest.mark.parametrize("budget", ["raw", "decoded"])
def test_independent_gzip_boundaries(run, mcp, network, monkeypatch, budget):
    real_decoder = zlib.decompressobj
    allowances = []

    class ObservedDecoder:
        def __init__(self, *args, **kwargs):
            self.inner = real_decoder(*args, **kwargs)
            self.produced = 0

        def decompress(self, data, max_length=0):
            allowances.append((max_length, LIMIT + 1 - self.produced))
            assert 0 < max_length <= LIMIT + 1 - self.produced, "gzip output allocation must be bounded"
            output = self.inner.decompress(data, max_length)
            self.produced += len(output)
            return output

        def __getattr__(self, key):
            return getattr(self.inner, key)

    monkeypatch.setattr(zlib, "decompressobj", ObservedDecoder)

    def member(size):
        if budget == "raw":
            data = padded_gzip(size)
            assert len(data) == size
            return data
        return gzip.compress(b"x\n" * 5 + b"y" * (size - 10), mtime=0)

    async def check():
        async with fetch_client(mcp, network) as client:
            network.routes["first.test", "/start"] = chunked([member(LIMIT)], encoding="gzip")
            reply = await mcp.call(client, "fetch_url", url=START)
            assert reply["page_id"] and reply["quoted_data"]["lines"][0] == ("small" if budget == "raw" else "x")
            allowances.clear()
            tail = b"unused tail"
            network.routes["first.test", "/start"] = chunked([member(LIMIT + 1), tail], encoding="gzip")
            await denied(client, START)
            assert network.streams[-1].closed
            assert any(tail in chunk for chunk in network.streams[-1].pending)
            if budget == "decoded":
                assert allowances and all(0 < used <= remaining for used, remaining in allowances)

    run(check())


@pytest.mark.parametrize("stage", ["resolve", "connect", "tls", "read"])
def test_pending_operation_cancelled_after_redirect(run, mcp, network, monkeypatch, stage):
    network.routes["first.test", "/start"] = redirect("https://second.test/end")
    network.routes["second.test", "/end"] = response()

    async def check():
        async with fetch_client(mcp, network) as client:
            await assert_body(mcp, client, START, "allowed body")
            network.streams.clear()
            loop = asyncio.get_running_loop()
            clock = loop.time
            offset = 0
            cancelled = []

            def advance(seconds):
                nonlocal offset
                offset += seconds
                network.now += seconds

            async def stall():
                waiter = loop.create_future()
                # Advance exactly to the original deadline while the operation is suspended.
                loop.call_soon(advance, 4)

                def watchdog(turns):
                    if waiter.done():
                        return
                    if turns:
                        loop.call_soon(watchdog, turns - 1)
                    else:
                        waiter.set_exception(AssertionError("shared deadline did not cancel pending operation"))

                loop.call_soon(watchdog, 100)
                try:
                    await waiter
                except asyncio.CancelledError:
                    cancelled.append(stage)
                    raise

            original_resolve = network.resolve

            async def resolve(host):
                if host == "second.test":
                    advance(6)
                    if stage == "resolve":
                        await stall()
                return await original_resolve(host)

            # fetch_client captures the resolver at app construction. Reopen for the stalled hop.
            monkeypatch.setattr(network, "resolve", resolve)
            original_connect = network.connect_tcp

            async def connect(host, *args, **kwargs):
                if host == OTHER and stage == "connect":
                    await stall()
                stream = await original_connect(host, *args, **kwargs)
                if host == OTHER and stage in {"tls", "read"}:

                    async def pending(*args, **kwargs):
                        await stall()

                    monkeypatch.setattr(stream, "start_tls" if stage == "tls" else "read", pending)
                return stream

            monkeypatch.setattr(network, "connect_tcp", connect)
            monkeypatch.setattr(loop, "time", lambda: clock() + offset)
            async with fetch_client(mcp, network) as stalled_client:
                await denied(stalled_client, START)
                assert cancelled == [stage]
                assert network.streams and all(stream.closed for stream in network.streams)

    run(check())


def test_outbound_guard_after_loop_creation(run, monkeypatch):
    """Both the host's default loop and the outbound tripwires work without sending a packet."""
    import socket

    def unexpected_fallthrough(*args):
        raise AssertionError("outbound guard was not installed")

    # These synthetic arguments never reach the OS, even if a guard regresses.
    original_connect = socket.socket.connect
    sentinel = object()

    def offline_connect(sock, address):
        if address is sentinel:
            unexpected_fallthrough()
        return original_connect(sock, address)

    monkeypatch.setattr(socket.socket, "connect", offline_connect)
    monkeypatch.setattr(socket, "getaddrinfo", unexpected_fallthrough)

    async def check():
        assert asyncio.get_running_loop().is_running()
        with socket.socket() as sock, pytest.raises(pytest.fail.Exception, match="real DNS or TCP called"):
            sock.connect(sentinel)
        with pytest.raises(pytest.fail.Exception, match="real DNS or TCP called"):
            socket.getaddrinfo("offline.fixture.invalid", 443)

    run(check())
