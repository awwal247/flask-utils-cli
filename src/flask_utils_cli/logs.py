"""Read and follow the project log file."""
from __future__ import annotations

import re
import time
from collections import deque
from pathlib import Path
from typing import Callable, Iterator, List, Optional, Tuple

LEVELS = ("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL")

_HEADER = re.compile(
    r"^\d{4}-\d{2}-\d{2}[ T][\d:,.]+\s+(DEBUG|INFO|WARNING|ERROR|CRITICAL)\b"
)


class LevelFilter:
    """Keep lines at or above a level; tracebacks follow their header line."""

    def __init__(self, minimum: Optional[str] = None) -> None:
        self.minimum = LEVELS.index(minimum.upper()) if minimum else None
        self._keep = minimum is None

    def accept(self, line: str) -> bool:
        if self.minimum is None:
            return True
        match = _HEADER.match(line)
        if match:
            self._keep = LEVELS.index(match.group(1)) >= self.minimum
        return self._keep


def tail_logs(path: Path, lines: int, flt: LevelFilter) -> Tuple[List[str], int]:
    """Return the last ``lines`` accepted lines and the byte offset reached."""
    tail: deque = deque(maxlen=max(lines, 0))
    with path.open("rb") as fh:
        for raw in fh:
            line = raw.decode("utf-8", "replace").rstrip("\r\n")
            if flt.accept(line):
                tail.append(line)
        return list(tail), fh.tell()


def follow(
    path: Path,
    flt: LevelFilter,
    offset: int = 0,
    poll: float = 0.5,
    sleep: Callable[[float], None] = time.sleep,
    should_stop: Callable[[], bool] = lambda: False,
) -> Iterator[str]:
    """Yield new complete lines as they are appended (survives rotation)."""
    while not should_stop():
        try:
            size = path.stat().st_size
        except FileNotFoundError:
            offset = 0
        else:
            if size < offset:  # truncated or rotated
                offset = 0
            if size > offset:
                with path.open("rb") as fh:
                    fh.seek(offset)
                    data = fh.read()
                end = data.rfind(b"\n")
                if end != -1:  # only emit complete lines
                    chunk = data[: end + 1]
                    offset += len(chunk)
                    for line in chunk.decode("utf-8", "replace").splitlines():
                        if flt.accept(line):
                            yield line
        sleep(poll)
