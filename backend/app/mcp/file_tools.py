"""UTF-8 file tools over the project path fence."""

import asyncio
import os
import stat
from collections import deque
from contextlib import closing
from pathlib import Path

from fastmcp.tools.base import ToolResult

from . import limits
from .path_fence import PathDenied, env_names, open_fenced, resolve_path, write_fenced
from .results import Results, json_result


class FileTools:
    def __init__(self, root: Path, results: Results):
        self.root = root
        self.results = results

    def _relative(self, raw: str) -> str:
        return (self.root / raw).relative_to(self.root).as_posix()

    def _text(self, raw: str, cap: int) -> tuple[str, int]:
        with open_fenced(self.root, raw) as fd:
            if os.fstat(fd).st_size > cap:
                raise PathDenied()
            with os.fdopen(fd, "rb", closefd=False) as file:
                data = file.read(cap + 1)
        if len(data) > cap:
            raise PathDenied()
        text = data.decode("utf-8").replace("\r\n", "\n").replace("\r", "\n")
        if Path(raw).name.casefold() == ".env.example":
            text = env_names(text)
        return text, len(data)

    async def read_file(self, path: str) -> ToolResult:
        """Return a file's path, byte count and a pointer to its UTF-8 text."""
        text, size = await asyncio.to_thread(self._text, path, limits.MAX_READ_BYTES)
        return json_result(path=self._relative(path), size_bytes=size, result_id=self.results.save(text))

    async def write_file(self, path: str, text: str) -> ToolResult:
        """Atomically write UTF-8 text to a file in an existing project directory."""
        await asyncio.to_thread(write_fenced, self.root, path, text)
        return json_result(path=self._relative(path), bytes_written=len(text.encode("utf-8")))

    def _entries(self, raw: str):
        with open_fenced(self.root, raw, directory=True) as fd:
            folder = self._relative(raw)
            with os.scandir(self.root / folder if os.name == "nt" else fd) as entries:
                for entry in entries:
                    child = (Path(folder) / entry.name).as_posix()
                    try:
                        path = resolve_path(self.root, child)
                        is_dir = stat.S_ISDIR(path.lstat().st_mode)
                    except (OSError, PathDenied):
                        yield None
                    else:
                        yield child, is_dir

    def _list(self, raw: str):
        names = []
        truncated = False
        with closing(self._entries(raw)) as entries:
            for index, entry in enumerate(entries):
                if index == limits.MAX_DIR_ENTRIES:
                    truncated = True
                    break
                if entry:
                    names.append(Path(entry[0]).name)
        return sorted(names), truncated

    async def list_dir(self, path: str) -> ToolResult:
        """Return an entry count and a pointer to the visible directory listing."""
        names, truncated = await asyncio.to_thread(self._list, path)
        return json_result(
            path=self._relative(path),
            entry_count=len(names),
            truncated=truncated,
            result_id=self.results.save("\n".join(names)),
        )

    def _search(self, raw: str, query: str):
        if not query:
            raise ValueError("A literal search term is required.")
        pending = deque([raw])
        inspected = 0
        hits = []
        while pending:
            folder = pending.popleft()
            try:
                with closing(self._entries(folder)) as entries:
                    for entry in entries:
                        inspected += 1
                        if inspected > limits.MAX_SEARCH_FILES:
                            return hits
                        if not entry:
                            continue
                        child, is_dir = entry
                        if is_dir:
                            pending.append(child)
                            continue
                        try:
                            text, _ = self._text(child, limits.MAX_SEARCH_FILE_BYTES)
                        except (OSError, PathDenied, UnicodeError):
                            continue
                        for number, line in enumerate(text.splitlines(), 1):
                            if query in line:
                                hits.append(f"{child}:{number}: {line}")
                                if len(hits) == limits.MAX_SEARCH_HITS:
                                    return hits
            except PathDenied:
                if folder == raw:
                    raise
        return hits

    async def search_files(self, path: str, query: str) -> ToolResult:
        """Search visible UTF-8 files for literal text and return a pointer to matching lines."""
        hits = await asyncio.to_thread(self._search, path, query)
        return json_result(match_count=len(hits), result_id=self.results.save("\n".join(hits)))
