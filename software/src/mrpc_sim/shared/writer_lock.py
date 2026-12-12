"""Nonblocking, process-scoped ownership of proposal-store writers.

The run's resolved parent also owns the shared timing CSV. Lock its directory
inode rather than creating a lock marker that can become stale or be unlinked.
All cooperating proposal writers under that parent are mutually exclusive.
Unix advisory locking on a supporting filesystem is required. This is not a
reader lock, distributed lease, or guard against noncooperating file writers.
"""
from contextlib import contextmanager
import errno
import fcntl
import os


@contextmanager
def proposal_writer_lock(parent):
    fd = os.open(parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as error:
            if error.errno in (errno.EACCES, errno.EAGAIN):
                raise RuntimeError(f"proposal store already has an active writer: {parent}") from error
            raise
        # Closing the descriptor releases the advisory lock, including on
        # exceptional exit. No stale filesystem marker needs removal.
        yield
    finally:
        os.close(fd)
