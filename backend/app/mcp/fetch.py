"""Fetch bounded public HTTP text over a fresh, IP-pinned connection per hop."""

import asyncio
import ipaddress
import re
import socket
import ssl
import time
import zlib
from html.parser import HTMLParser
from urllib.parse import urlsplit

import httpcore
import httpx
from fastmcp.tools.base import ToolResult

from backend.app.hooks.result_limit import RESULT_LIMIT, wire_json

from .results import Results, ResultTooLarge, json_result

_BODY_LIMIT = 1024 * 1024
_REDIRECTS = {301, 302, 303, 307, 308}
_DOMAIN = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", re.ASCII)


async def _resolve(host):
    records = await asyncio.get_running_loop().getaddrinfo(host, None, type=socket.SOCK_STREAM)
    return [record[4][0] for record in records]


def _public(value):
    address = ipaddress.ip_address(value)
    if isinstance(address, ipaddress.IPv6Address):
        if address.scope_id or address.is_site_local or address.sixtofour or address.teredo:
            raise ValueError
        if address.ipv4_mapped:
            return _public(str(address.ipv4_mapped))
        if address in ipaddress.ip_network("64:ff9b::/96"):
            _public(str(ipaddress.IPv4Address(int(address) & 0xFFFFFFFF)))
    if not address.is_global or address.is_multicast or address.is_reserved:
        raise ValueError
    return str(address)


def _validate_reference(value):
    if not value or any(ord(c) < 33 or ord(c) == 127 for c in value) or "\\" in value:
        raise ValueError
    parts = urlsplit(value)
    if "@" in parts.netloc or (parts.scheme and not parts.netloc):
        raise ValueError
    if value.startswith("//") and not parts.netloc:
        raise ValueError


def _url(value):
    _validate_reference(value)
    url = httpx.URL(value)
    if url.scheme not in {"http", "https"} or url.port not in {None, 80, 443} or not url.raw_host or url.userinfo:
        raise ValueError
    return url


async def _destination(host, resolve):
    try:
        ipaddress.ip_address(host)
    except ValueError:
        labels = host.removesuffix(".").split(".")
        if (
            len(host) > 254
            or not all(_DOMAIN.fullmatch(label) for label in labels)
            or all(re.fullmatch(r"(?:[0-9]+|0x[0-9a-f]+)", label) for label in labels)
        ):
            raise ValueError from None
        answers = [_public(value) for value in await resolve(host)]
        if not answers:
            raise ValueError
        return answers[0]
    return _public(host)


class _Page(HTMLParser):
    blocks = frozenset(
        [
            "address",
            "article",
            "aside",
            "blockquote",
            "br",
            "dd",
            "div",
            "dl",
            "dt",
            "footer",
            "h1",
            "h2",
            "h3",
            "h4",
            "h5",
            "h6",
            "header",
            "hr",
            "li",
            "main",
            "nav",
            "ol",
            "p",
            "pre",
            "section",
            "table",
            "td",
            "th",
            "tr",
            "ul",
        ]
    )

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.body = []
        self.title = []
        self.in_title = False
        self.hidden = 0

    def handle_starttag(self, tag, attrs):
        if tag in {"head", "script", "style", "template"}:
            self.hidden += 1
        elif tag == "title":
            self.in_title = True
        elif not self.hidden and tag in self.blocks:
            self.body.append("\n")

    def handle_endtag(self, tag):
        if tag in {"head", "script", "style", "template"}:
            self.hidden = max(0, self.hidden - 1)
        elif tag == "title":
            self.in_title = False
        elif not self.hidden and tag in self.blocks:
            self.body.append("\n")

    def handle_data(self, data):
        if self.in_title:
            self.title.append(data)
        elif not self.hidden:
            self.body.append(data)


async def _body(response, headers, check_time):
    media = headers.get("content-type", "").partition(";")[0].strip().lower()
    encoding = headers.get("content-encoding", "identity").strip().lower()
    if media not in {"text/html", "text/plain"} or encoding not in {"identity", "gzip"}:
        raise ValueError
    if "content-length" in headers and int(headers["content-length"]) > _BODY_LIMIT:
        raise ResultTooLarge
    raw_size = 0
    data = bytearray()
    decoder = None
    async for chunk in response.aiter_stream():
        check_time()
        raw_size += len(chunk)
        if raw_size > _BODY_LIMIT:
            raise ResultTooLarge
        if encoding == "identity":
            data.extend(chunk)
            continue
        while chunk:
            if decoder is None or decoder.eof:
                decoder = zlib.decompressobj(16 + zlib.MAX_WBITS)
            data.extend(decoder.decompress(chunk, _BODY_LIMIT + 1 - len(data)))
            if len(data) > _BODY_LIMIT:
                raise ResultTooLarge
            chunk = decoder.unused_data
    check_time()
    if encoding == "gzip" and (decoder is None or not decoder.eof):
        raise ValueError
    # httpx parses the declared charset using the same response headers.
    charset = httpx.Response(200, headers=headers).charset_encoding or "utf-8"
    text = data.decode(charset)
    if media == "text/plain":
        return "", text
    page = _Page()
    page.feed(text)
    page.close()
    lines = (line.strip() for line in "".join(page.body).splitlines())
    return "".join(page.title).strip(), "\n".join(line for line in lines if line)


class Fetch:
    def __init__(self, results: Results, resolver=None, network_backend=None, clock=None, ssl_context=None):
        self.results = results
        self.resolve = resolver or _resolve
        self.network = network_backend
        self.clock = clock or time.monotonic
        self.ssl = ssl_context or ssl.create_default_context()
        if not self.ssl.check_hostname or self.ssl.verify_mode != ssl.CERT_REQUIRED:
            raise ValueError("Verified TLS required.")

    async def fetch_url(self, url: str) -> ToolResult:
        """Fetch public HTML or plain text and return a quoted preview and page ID."""
        deadline = self.clock() + 10

        def check_time():
            if self.clock() >= deadline:
                raise TimeoutError

        async with asyncio.timeout(10):
            current = _url(url)
            for hop in range(6):
                check_time()
                host = current.raw_host.decode("ascii")
                ip = await _destination(host, self.resolve)
                check_time()
                target = httpcore.URL(scheme=current.scheme, host=ip, port=current.port, target=current.raw_path)
                headers = {"Host": current.netloc, "Accept-Encoding": "gzip, identity"}
                # httpcore owns the connection after TLS succeeds. During a cancelled
                # handshake only the TCP stream exists and the pool cannot close it.
                tcp = None

                async def trace(event, info):
                    nonlocal tcp
                    if event == "connection.connect_tcp.complete":
                        tcp = info["return_value"]
                    elif event == "connection.start_tls.complete":
                        tcp = None

                try:
                    async with (
                        httpcore.AsyncConnectionPool(ssl_context=self.ssl, network_backend=self.network) as pool,
                        pool.stream(
                            "GET", target, headers=headers, extensions={"sni_hostname": host, "trace": trace}
                        ) as response,
                    ):
                        tcp = None
                        check_time()
                        received = httpx.Headers(response.headers)
                        if response.status in _REDIRECTS:
                            if hop == 5:
                                raise ValueError
                            location = received["location"]
                            _validate_reference(location)
                            following = _url(str(current.join(location)))
                            if current.scheme == "https" and following.scheme != "https":
                                raise ValueError
                            current = following
                            continue
                        if not 200 <= response.status < 300:
                            raise ValueError
                        title, body = await _body(response, received, check_time)
                        break
                finally:
                    if tcp is not None:
                        await tcp.aclose()
            check_time()
            page_id = self.results.save(body)
            lines = body.splitlines()[:5]
            # Keep the original page ID even when a title or a single line is enormous.
            width = RESULT_LIMIT
            while True:
                result = json_result(
                    page_id=page_id, quoted_data={"title": title[:width], "lines": [s[:width] for s in lines]}
                )
                if len(wire_json(result)) <= RESULT_LIMIT:
                    return result
                width //= 2
