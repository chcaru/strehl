"""Review qf-hotsites: decoding (LibRaw, not the engine), the journal, the maps, and the code under review through a small library
(scratch/harness: strehl-core's own `stand_outs`, `recurring` and `HotSites`, so no second writing of the arithmetic)."""
import ctypes as C
import json
import os
import pathlib
import re
import struct
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import rawpy

S = pathlib.Path('C:/strehl-scratch/impl/qf-review-hotsites')
CAPS = pathlib.Path('C:/strehl-scratch/impl/rig/caps')
J = CAPS / 'javanica'
P1, P2, P3 = J / 'stack-1797937805213-651', J / 'stack-1797942814101-651', J / 'stack-1797948399444-651'
UNION = CAPS / 'javanica-union' / 'passes-1-2-3'
DARK8 = CAPS / 'night11' / 'D' / 'stack-1797593953729-115392'
S05 = pathlib.Path('D:/StrehlCaptures/stack-1796590004308-2293')
TOOL = 'C:/strehl-scratch/impl/qf-hotsites/bin/strehl-raw-archive.exe'      # restores the camera's file, checked by its own hash
W, H, X0, Y0 = 9504, 6336, 32, 20
RB = np.array([(-2, -2), (0, -2), (2, -2), (-2, 0), (2, 0), (-2, 2), (0, 2), (2, 2)])
GR = np.array([(-1, -1), (1, -1), (-1, 1), (1, 1), (0, -2), (0, 2), (-2, 0), (2, 0)])

_l = C.CDLL(str(S / 'harness/target/release/hs_harness.dll'))
P = C.c_void_p
_l.hs_stand_outs.restype = _l.hs_recurring.restype = C.c_size_t
_l.hs_repair.restype = _l.hs_sigma.restype = C.c_float
_l.hs_stand_outs.argtypes = [P, C.c_size_t, C.c_size_t, P, P, C.c_size_t]
_l.hs_recurring.argtypes = [C.c_size_t, P, P, P, P, C.c_size_t, C.c_size_t, C.c_double, P, P, C.c_size_t, P]
_l.hs_repair.argtypes = [P, C.c_size_t, C.c_size_t, C.c_size_t, P, P, C.c_float, P]
_l.hs_sigma.argtypes = [C.c_size_t, C.c_size_t, C.c_float]


def sigma(x, y, level):
    return _l.hs_sigma(x, y, level)


def stand_outs(fr):
    """The program's own candidates of one group: (n, 2) places, (n, 2) excess and spread."""
    fr = [np.ascontiguousarray(f) for f in fr]
    p = (P * 4)(*[f.ctypes.data for f in fr])
    cap = 4_000_000
    xy, es = np.empty((cap, 2), np.uint32), np.empty((cap, 2), np.float32)
    n = _l.hs_stand_outs(p, fr[0].shape[1], fr[0].shape[0], xy.ctypes.data, es.ctypes.data, cap)
    assert n <= cap
    return xy[:n].copy(), es[:n].copy()


def recurring(lists, place, scale=1.0):
    """The program's own map: places, (low, high, seen), and how many it left alone as still."""
    cnt = np.array([len(a) for a, _ in lists], np.uintp)
    xy, es = np.concatenate([a for a, _ in lists]), np.concatenate([b for _, b in lists])
    pl = np.asarray(place, np.float64).copy()
    oxy, o, still = np.empty((200000, 2), np.uint32), np.empty((200000, 3), np.float32), C.c_size_t()
    n = _l.hs_recurring(len(lists), cnt.ctypes.data, xy.ctypes.data, es.ctypes.data, pl.ctypes.data, W, H, scale, oxy.ctypes.data,
                        o.ctypes.data, 200000, C.byref(still))
    return oxy[:n].copy(), o[:n].copy(), still.value


def repair(frame, xy, lh, factor=np.nan):
    """The program's own repair of one frame, in place; returns the factor and the number of samples changed."""
    xy, lh, ch = np.ascontiguousarray(xy, np.uint32), np.ascontiguousarray(lh, np.float32), C.c_size_t()
    assert frame.flags.c_contiguous and frame.dtype == np.uint16
    f = _l.hs_repair(frame.ctypes.data, frame.shape[1], frame.shape[0], len(xy), xy.ctypes.data, lh.ctypes.data, factor, C.byref(ch))
    return f, ch.value


def decode(folder, name):
    """The active area, u16, black 512 included."""
    src = pathlib.Path(folder) / (name + '.straw')
    (S / 'tmp').mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=S / 'tmp') as t:
        if src.exists():
            subprocess.run([TOOL, 'restore', str(src), '--output-dir', t], check=True, capture_output=True, creationflags=0x4000)
            p = pathlib.Path(t) / name
        else:
            p = pathlib.Path(folder) / name
        with rawpy.imread(str(p)) as r:
            v = r.raw_image_visible.copy()
    return v[Y0:Y0 + H, X0:X0 + W].copy()


_ex = ThreadPoolExecutor(4)


def group(folder, files):
    return list(_ex.map(lambda n: decode(folder, n), files))


def groups(folder):
    """The base four-shot groups in the order the program folds them: lists of file names."""
    out = {}
    for line in open(pathlib.Path(folder) / 'events.jsonl', encoding='utf-8'):
        e = json.loads(line)
        if e['event'] != 'capture_buffered':
            continue
        d = e['data']
        f = sorted(d['response']['files'], key=lambda f: f['member_index'])
        tier = f[0].get('tier') or d.get('tier') or 'base'
        if tier == 'base' and len(f) == 4:
            out[d.get('ordinal', f[0].get('plane'))] = [v['name'] for v in f]
    return [out[k] for k in sorted(out)]


def placements(path):
    f = lambda h: struct.unpack('>d', bytes.fromhex(h))[0]                                   # noqa: E731
    out = {}
    for s in open(path, encoding='utf-8'):
        m = re.match(r'(\d+) placed (\w{16}) (\w{16}) (\w{16}) (\w{16})', s)
        if m:
            out[int(m[1])] = [f(m[i]) for i in range(2, 6)]
    return np.array([out[k] for k in sorted(out)])


def to_ref(p, x, y):
    """Sensor px of a plane with placement p to reference sensor px."""
    a, b = complex(p[0], p[1]), complex(p[2], p[3])
    q = ((np.asarray(x) - W / 2 + .5) + 1j * (np.asarray(y) - H / 2 + .5)) / 2
    r = 2 * (q - b) / a
    return r.real + W / 2 - .5, r.imag + H / 2 - .5


def from_ref(p, x, y):
    a, b = complex(p[0], p[1]), complex(p[2], p[3])
    q = ((np.asarray(x) - W / 2 + .5) + 1j * (np.asarray(y) - H / 2 + .5)) / 2
    r = 2 * (a * q + b)
    return r.real + W / 2 - .5, r.imag + H / 2 - .5


def spread(n, k=8):
    """The program's own choice of sampled groups (hot-sites.rs `spread`)."""
    return list(range(n)) if n <= k else [(i * (n - 1) + (k - 1) // 2) // (k - 1) for i in range(k)]


def ring_xy(x, y):
    x, y = np.asarray(x).astype(int), np.asarray(y).astype(int)
    o = np.where(((x + y) % 2 == 1)[:, None, None], GR[None], RB[None])
    return np.clip(x[:, None] + o[..., 0], 0, W - 1), np.clip(y[:, None] + o[..., 1], 0, H - 1)


def read_map(path):
    m = np.loadtxt(path, skiprows=2, ndmin=2)
    return m[:, :2].astype(np.uint32), m[:, 2:4].astype(np.float32), m[:, 4].astype(int)


def solved(run):
    """The in-focus map a run solved and folded with (its cache also holds the ordinary one)."""
    return next(f for f in sorted((S / 'runs' / run).glob('solved-*.warpmap.txt')) if 'S4-infocus' in f.read_text(encoding='utf-8'))
