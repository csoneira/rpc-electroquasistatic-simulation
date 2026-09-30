from __future__ import annotations

import sys
import time


class ProgressBar:
    """Small dependency-free terminal progress bar for command-line scripts."""

    def __init__(self, title: str, width: int = 30):
        self.title = title
        self.width = width
        self.started = time.monotonic()
        self.last_draw = 0.0
        self.last_bucket = -1
        self.is_tty = sys.stderr.isatty()
        self.last_line_length = 0

    def update(self, fraction: float, label: str = "", force: bool = False):
        fraction = min(1.0, max(0.0, float(fraction)))
        now = time.monotonic()
        bucket_size = 1 if self.is_tty else 10
        bucket = int(fraction * 100) // bucket_size
        if not force:
            if self.is_tty and now - self.last_draw < 0.1 and bucket == self.last_bucket:
                return
            if not self.is_tty and bucket == self.last_bucket:
                return

        filled = round(self.width * fraction)
        bar = "#" * filled + "-" * (self.width - filled)
        elapsed = now - self.started
        suffix = f" | {label}" if label else ""
        line = f"{self.title}: [{bar}] {fraction:6.1%} {elapsed:7.1f}s{suffix}"
        if self.is_tty:
            padding = " " * max(0, self.last_line_length - len(line))
            print("\r" + line + padding, end="", file=sys.stderr, flush=True)
            self.last_line_length = len(line)
        else:
            print(line, file=sys.stderr, flush=True)
        self.last_draw = now
        self.last_bucket = bucket

    def finish(self, label: str = "Done"):
        self.update(1.0, label, force=True)
        if self.is_tty:
            print(file=sys.stderr, flush=True)
