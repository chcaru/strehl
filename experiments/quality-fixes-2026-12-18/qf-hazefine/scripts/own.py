"""The reviewer's own reader and measures. Imports nothing of the lane. Upright place (ux, uy) = master px (9503 - uy, ux)."""
import json
import numpy as np
from scipy.ndimage import gaussian_filter

W = 'G:/strehl-work/qf-pitfloor/window/'
OUT = 'G:/strehl-work/qf-review-pitfloor/'
# colour -> its site planes at (row, column) (0,0) (0,1) (1,0) (1,1) of the 2 x 2
SITES = ((0, 6, 8, 10), (4, 1, 2, 11), (5, 7, 9, 3))


class Win:
    def __init__(s, name):
        s.dir = W + name + '/'
        s.meta = json.load(open(s.dir + 'window.json'))
        s.x, s.y, s.w, s.h = s.meta['rect_px']
        s.fold = np.load(s.dir + 'fold-planes.npy')
        with open(s.dir + 'planes.npy', 'rb') as f:
            v = np.lib.format.read_magic(f)
            s.shape, fortran, s.dtype = (np.lib.format.read_array_header_1_0 if v == (1, 0) else np.lib.format.read_array_header_2_0)(f)
            s.start = f.tell()
        assert not fortran
        s.n = s.shape[0]

    def plane(s, j, count=12):
        # read, not mapped: mapped files count towards the working set
        size = int(np.prod(s.shape[1:]))
        n = int(np.prod(s.shape[2:])) * count
        return np.fromfile(s.dir + 'planes.npy', s.dtype, n, offset=s.start + 4 * size * j).reshape(count, *s.shape[2:])

    def took(s, k):
        return np.load(s.dir + 'took-%d.npy' % k)[0]

    def at(s, ux, uy):
        """(row, column) of an upright place in this window's px."""
        return ux - s.y, 9503 - uy - s.x

    def up(s, r, c):
        return r + s.y, 9503 - c - s.x


def pic(v, colour=1):
    """Site planes (12, h, w) -> one colour in picture px."""
    a = SITES[colour]
    o = np.empty((2 * v.shape[1], 2 * v.shape[2]), np.float32)
    o[0::2, 0::2], o[0::2, 1::2], o[1::2, 0::2], o[1::2, 1::2] = v[a[0]], v[a[1]], v[a[2]], v[a[3]]
    return o


def dog(v, a=.8, b=3., rel=True):
    v = v.astype(np.float64)
    lo = gaussian_filter(v, b)
    d = gaussian_filter(v, a) - lo
    return d / np.maximum(lo, 1.) if rel else d


def upright(v):
    """A master-oriented crop (row = ux, column = 9503 - uy) as it stands upright: x = ux to the right, y = uy down."""
    return v.T[::-1]


class Old:
    """The beetle's patches: another lane's dump of the same fold (raw f32 files), cut as the lane under review cut it."""
    dir = 'G:/strehl-work/qf-review-hazerule/dump-sternocera/'
    size, cut = (1408, 1792), np.s_[:, 128:1408, 1024:1792]

    def __init__(s):
        import glob
        import os
        s.last = max(int(os.path.basename(f).split('-')[0][1:]) for f in glob.glob(s.dir + 'p*-f000-r0.f32'))
        s.n = len(glob.glob(s.dir + 'p%d-f*-r0.f32' % s.last))
        fin = max(int(os.path.basename(f).split('-')[0][6:]) for f in glob.glob(s.dir + 'finish*-r0.f32') if 'blend' not in f)
        s.fold = np.fromfile(s.dir + 'finish%d-r0.f32' % fin, '<f4').reshape(12, *s.size)[s.cut]
        s.x, s.y, s.w, s.h = 2 * (1792 + 1024), 2 * (640 + 128), 1536, 2560

    def plane(s, j, count=12):
        n = s.size[0] * s.size[1] * count
        return np.fromfile(s.dir + 'p%d-f%03d-r0.f32' % (s.last, j), '<f4', n).reshape(count, *s.size)[s.cut]

    at, up = Win.at, Win.up


def opened(name):
    return Old() if name == 'beF' else Win(name)
