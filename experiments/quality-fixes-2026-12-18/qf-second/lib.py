"""Shared by the blind read of the second beetle. Upright: rows y, columns x of the full picture. Masters and other lanes' files are only read; no folder of a capture is printed."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(float(__import__('os').environ.get('MEM_GB', 2.5)))
import json, os, pathlib, subprocess, time
ME = pathlib.Path('G:/strehl-work/qf-second'); OUT, SEEN, TMP = ME / 'out', ME / 'seen', ME / 'tmp'; HERE = pathlib.Path(__file__).resolve().parent
TREE = pathlib.Path('C:/strehl-scratch/impl/wt/qf-second'); BIN = 'G:/strehl-work/help-run/bin/'; PROGRAM = BIN + 'strehl-main-4abc586fd.exe'
os.environ.update(BENCH_STORE=str(ME / 'store'), BENCH_HOME=str(ME / 'home'), BENCH_LANE='qf-second', BENCH_PROGRAM=PROGRAM, BENCH_HISTORY=BIN + 'strehl-history-main-4abc586fd.exe', BENCH_LOCKS='C:/strehl-scratch/impl/locks')
for k in ('LOCALAPPDATA', 'APPDATA', 'TEMP', 'TMP'): os.environ[k] = str(ME / ('local' if 'APP' in k else 'tmp'))
import numpy as np, cv2, tifffile
sys.path.insert(0, str(TREE / 'scripts')); cv2.setNumThreads(4)
WHOLE = pathlib.Path('G:/strehl-work/qf-pitcard/whole'); C27 = pathlib.Path('G:/strehl-work/qf-c27/masters'); OWN = pathlib.Path('G:/strehl-work/agent-develop-cyphogastra')
CHOSEN = {'harsh': C27 / 'cyphogastra-night/ring-floor-hits', 'crossed': C27 / 'cyphogastra-crossed/ring-floor-hits'}; NAME = {'harsh': 'second', 'crossed': 'second-crossed'}
ARMS = {'harsh': ('unset', 'cure', 'guard', 'cure-guard', 'untied'), 'crossed': ('unset', 'cure')}
PAIRS = {'harsh': [('unset', a) for a in ('cure', 'guard', 'cure-guard', 'untied')] + [('cure', 'cure-guard')], 'crossed': [('unset', 'cure')]}        # cure3 is cure, byte for byte (rule-change.txt)
SWITCHES = dict(STREHL_GLINT_LAYER_RING='layer', STREHL_PYRAMID_COARSE_EVIDENCE='relative-contrast', STREHL_SITE_HITS='reject')
CENTRES = [(3230, 2200), (3230, 4900), (3230, 7600)]; SIZE = 1600; DN = 14848.; H, W = 9504, 6336
where = lambda c, a: WHOLE / f'{NAME[c]}-{a}'
have = lambda c: [a for a in ARMS[c] if (where(c, a) / 'master.tiff').is_file() and (where(c, a) / 'run.json').is_file()]
_m = {}
def master(c, a):
    """The linear master, upright, 1.0 = 14,848 DN."""
    if (ME / 'up' / f'{c}-{a}.npy').exists(): return np.load(ME / 'up' / f'{c}-{a}.npy', mmap_mode='r')
    if (c, a) not in _m: _m[c, a] = np.rot90(tifffile.memmap(where(c, a) / 'master.tiff', mode='r'))
    return _m[c, a]
def part(c, a, y0, y1, x0=0, x1=W): return np.ascontiguousarray(master(c, a)[y0:y1, x0:x1], 'f4') * DN
def animal(c):
    """The outline of the chosen picture's finishing (quarter size there), full size, 8 px inside it."""
    m = np.load(OWN / 'm/floor/mask4.npy').astype('u1'); m = cv2.erode(m, np.ones((5, 5), 'u1')); return cv2.resize(m, (W, H), interpolation=cv2.INTER_NEAREST) > 0
gb = lambda a, s: cv2.GaussianBlur(np.ascontiguousarray(a), (0, 0), s, borderType=cv2.BORDER_REPLICATE)
steady = lambda v: 2 / np.sqrt(.404) * np.sqrt(np.maximum(v, 0) + 4.4)
band = lambda s: gb(s, .8) - gb(s, 2.5)
def windows(c):
    """The kept windows of a capture, each with its border: [(x0, y0, window)]."""
    import bench; r = []
    for f in json.loads((OUT / f'windows-{c}.json').read_text()): w = bench.window(f['folder']).wide; r.append((*w.where(0, 0), w))
    return r
def lit(v, stops):
    """A 16 bit sRGB picture so many stops brighter, as 8 bit."""
    x = np.asarray(v, 'f4') / 65535
    if stops: l = np.where(x <= .04045, x / 12.92, ((x + .055) / 1.055) ** 2.4) * 2 ** stops; l = np.clip(l, 0, 1); x = np.where(l <= .0031308, l * 12.92, 1.055 * l ** (1 / 2.4) - .055)
    return (x * 255 + .5).astype('u1')
_s = {}
def seen(n):
    if n not in _s: _s[n] = np.rot90(tifffile.memmap(SEEN / f'{n}.tiff', mode='r'))
    return _s[n]
def cut(n, x, y, h=45, stops=0): return lit(seen(n)[y - h:y + h, x - h:x + h], stops)
def green(w, k):
    """The green of plane k of a wide window, upright, without the check of its hash (checked once by the first pass)."""
    _, _, a, b = w.about['rect']; o = np.empty((2 * b, 2 * a), 'f4'); n = a * b
    with open(w.folder / 'planes.bin', 'rb') as f:
        for (dx, dy, c), (at, l, *_) in zip(w.about['sites'], w.frames[k]['blocks']):
            if c != 1: continue
            f.seek(at)
            if l > n: p = np.frombuffer(f.read(4 * n), '<f4')
            else: p = np.frombuffer(f.read(2 * n), '<u2').astype('f4'); i = np.frombuffer(f.read(4 * l), '<u4'); p[i] = np.frombuffer(f.read(4 * l), '<f4')
            o[dy::2, dx::2] = p.reshape(b, a)
    return np.ascontiguousarray(np.rot90(o, w.turn))
