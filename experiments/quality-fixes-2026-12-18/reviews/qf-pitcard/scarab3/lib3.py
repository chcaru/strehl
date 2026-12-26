"""Shared by the round on the scarab at limit 3."""
import sys; sys.path.insert(0, r'G:\strehl-work\qf-review-pitcard\py')
from lib import *
import lib, tifffile
Q = pathlib.Path('G:/strehl-work/qf-review-pitcard/scarab3'); O = Q / 'out'
WIN = {'scarab': 'scarab', 'ground': '300be2a2eb35247acef07706', 'faults': '0d51e8906c6fe35784abf9c0'}
os.environ.update(BENCH_PROGRAM='G:/strehl-work/help-run/bin/strehl-main-a616c27f8.exe', LOCALAPPDATA=str(Q / 'local'), TEMP=str(Q / 'tmp'), TMP=str(Q / 'tmp'))
ARMS = {'C': 'unset', 'K2': 'cure', 'K3': 'cure3'}
M = matrix('scarab'); BACK = np.linalg.inv(M.astype('f8')).astype('f4')
def master(a): return np.rot90(tifffile.memmap('G:/strehl-work/qf-pitcard/whole/scarab-%s/master.tiff' % ARMS[a], mode='r'))
def green(a):
    """Green of the camera, DN, whole, upright."""
    v = master(a); o = np.empty(v.shape[:2], 'f4')
    for y in range(0, len(v), 512): o[y:y + 512] = np.asarray(v[y:y + 512], 'f4') @ BACK[:, 1]
    return o
def within(x, y, edge=0):
    """The kept windows that hold the place, the one it lies deepest in first."""
    r = []
    for k, f in WIN.items(): x0, y0, w, h = frame(f); d = min(x - x0, y - y0, x0 + w - x, y0 + h - y); d >= edge and r.append((-d, k))
    return [k for _, k in sorted(r)]
SHEET = [(3171, 1985), (2756, 1855), (4137, 4517), (2154, 3779), (2181, 3221), (2991, 3499), (4275, 5312), (4500, 4720), (4777, 6509), (4371, 4937), (4989, 5615), (3057, 4269), (3337, 4389), (1885, 7856)]
fresh = lambda x, y: all(np.hypot(x - a, y - b) > 60 for a, b in SHEET)
gb = lambda a, s: cv2.GaussianBlur(np.ascontiguousarray(a), (0, 0), s, borderType=cv2.BORDER_REPLICATE)
steady = lambda g: 2 / np.sqrt(.404) * np.sqrt(np.maximum(g, 0) + 4.4)
