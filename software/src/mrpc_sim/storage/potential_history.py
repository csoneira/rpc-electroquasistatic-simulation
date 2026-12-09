"""Bounded-memory potential histories with the existing NPZ store format."""
from shutil import copyfileobj
from tempfile import TemporaryFile
from zipfile import ZipFile

import numpy as np


class DiskPotentialHistory:
    """Append accepted rows to a temporary memory map."""

    def __init__(self, nodes):
        self._file = TemporaryFile(mode="w+b")
        self._nodes = nodes
        self._array = None
        self._length = 0

    def append(self, voltage):
        capacity = 0 if self._array is None else self._array.shape[0]
        if self._length == capacity:
            capacity = max(16, 2 * capacity)
            self._file.truncate(capacity * self._nodes * np.dtype(float).itemsize)
            self._array = np.memmap(self._file, dtype=float, mode="r+",
                                    shape=(capacity, self._nodes))
        self._array[self._length] = voltage
        self._length += 1

    def __len__(self):
        return self._length

    def __getitem__(self, index):
        if not 0 <= index < self._length:
            raise IndexError(index)
        return self._array[index]

    def array(self):
        if not self:
            return None
        return self._array[:self._length]


def load_history_memmap(path, name="potential_V"):
    """Stream the numeric NPY member from NPZ to a temporary file."""

    with TemporaryFile(mode="w+b") as stream, ZipFile(path) as archive:
        member_name = f"{name}.npy"
        if member_name not in archive.namelist():
            return None
        with archive.open(member_name) as member:
            copyfileobj(member, stream, length=1024 * 1024)
        stream.flush()
        stream.seek(0)
        version = np.lib.format.read_magic(stream)
        if version == (1, 0):
            shape, fortran_order, dtype = np.lib.format.read_array_header_1_0(stream)
        elif version == (2, 0):
            shape, fortran_order, dtype = np.lib.format.read_array_header_2_0(stream)
        else:
            raise ValueError(f"unsupported potential history format {version}")
        if dtype != np.dtype(float) or len(shape) != 2 or any(length < 1 for length in shape):
            raise ValueError("invalid potential history array")
        return np.memmap(stream, dtype=dtype, mode="r", offset=stream.tell(), shape=shape,
                         order="F" if fortran_order else "C")
