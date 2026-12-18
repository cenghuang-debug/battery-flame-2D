"""
Minimal reader for OpenFOAM volume fields (internalField only), ascii or binary
(label=32, scalar=64, as written by the CO2_sweep cases). No OpenFOAM install needed.

    read_internal(path, n_cells=None) -> np.ndarray, shape (n,) or (n, 3)
"""

import re
import numpy as np

_HDR_FORMAT = re.compile(rb"format\s+(\w+)\s*;")
_INTERNAL = re.compile(
    rb"internalField\s+(uniform|nonuniform)\s*(?:List<(scalar|vector)>)?\s*")


def read_internal(path, n_cells=None):
    data = open(path, "rb").read()
    m = _HDR_FORMAT.search(data)
    binary = bool(m) and m.group(1) == b"binary"
    m = _INTERNAL.search(data)
    if not m:
        raise ValueError(f"{path}: no internalField")
    kind, typ = m.group(1), m.group(2)
    pos = m.end()

    if kind == b"uniform":                           # uniform 0.2;  or  uniform (0 0 1);
        end = data.index(b";", pos)
        txt = data[pos:end].decode().strip().strip("()")
        val = np.array([float(v) for v in txt.split()])
        if n_cells is None:
            raise ValueError(f"{path}: uniform field needs n_cells")
        return np.full(n_cells, val[0]) if val.size == 1 else np.tile(val, (n_cells, 1))

    ncomp = 3 if typ == b"vector" else 1
    m_n = re.compile(rb"\s*(\d+)\s*\(").match(data, pos)  # count, then "("
    n = int(m_n.group(1))
    start = m_n.end()
    if binary:
        arr = np.frombuffer(data, dtype="<f8", count=n * ncomp, offset=start)
        if data[start + 8 * n * ncomp:start + 8 * n * ncomp + 1] != b")":
            raise ValueError(f"{path}: binary block not closed by ')'")
    else:
        end = data.index(b")\n;", start) if ncomp == 1 else data.index(b"\n)", start)
        txt = data[start:end].replace(b"(", b" ").replace(b")", b" ")
        arr = np.array(txt.split(), dtype=float)
        if arr.size != n * ncomp:
            raise ValueError(f"{path}: expected {n * ncomp} values, got {arr.size}")
    arr = np.array(arr, dtype=float)
    return arr.reshape(n, 3) if ncomp == 3 else arr
