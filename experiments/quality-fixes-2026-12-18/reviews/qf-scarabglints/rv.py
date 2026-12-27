"""The reviewer's own ground: guard, kept windows (read only), my store. Light of a master: upright, 1.0 = where the long exposure clips."""
import sys
sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard                                                                 # noqa: E402
memguard.limit(4)
import json, os, pathlib                                                        # noqa: E401,E402
R = pathlib.Path('G:/strehl-work/qf-review-scarabglints')
TREE = pathlib.Path('C:/strehl-scratch/impl/wt/qf-review-scarabglints')
HIS = pathlib.Path('G:/strehl-work/qf-scarabglints/out')                        # read only
KEPT = pathlib.Path('G:/strehl-work/tb3-window/store3')                         # read only
WHOLE = pathlib.Path('G:/strehl-work/qf-pitcard/whole')                         # read only
BIN = 'G:/strehl-work/help-run/bin/strehl-main-6fb285dc6.exe'
for d in ('store', 'home', 'local', 'tmp', 'out', 'look'):
    (R / d).mkdir(parents=True, exist_ok=True)
os.environ.update(BENCH_PROGRAM=BIN, BENCH_HISTORY='G:/strehl-work/help-run/bin/strehl-history-main-6fb285dc6.exe', BENCH_STORE=str(R / 'store'),
                  BENCH_HOME=str(R / 'home'), BENCH_LANE='qf-review-scarabglints', BENCH_LOCKS=r'C:\strehl-scratch\impl\locks', LOCALAPPDATA=str(R / 'local'),
                  APPDATA=str(R / 'local'), TEMP=str(R / 'tmp'), TMP=str(R / 'tmp'), STREHL_DECODE_THREADS='4', STREHL_READ_AHEAD_MB='2048',
                  STREHL_PYRAMID_WORKERS='2', PYTHONDONTWRITEBYTECODE='1')
os.environ.pop('BENCH_NEED_GB', None)
sys.dont_write_bytecode = True
LANE = TREE / 'experiments/quality-fixes-2026-12-18/qf-scarabglints'
sys.path[:0] = [str(TREE / 'scripts')]
import cv2, numpy as np                                                         # noqa: E401,E402
import bench                                                                    # noqa: E402
from bench import render                                                        # noqa: E402
import importlib.util as _u                                                     # noqa: E402
J = sys.modules['bench.judge']
cv2.setNumThreads(4)
_s = _u.spec_from_file_location('mask', LANE / 'mask.py'); M = _u.module_from_spec(_s); _s.loader.exec_module(M)      # what is reviewed

FOLDER = {'scarab-1': 'scarab', 'scarab-2': '300be2a2eb35247acef07706', 'scarab-3': '0d51e8906c6fe35784abf9c0'}
NAMES = ('scarab-3', 'scarab-2', 'scarab-1')
HAZE = {'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative-contrast'}
AFTER = {'STREHL_GLINT_LAYER_RING': 'layer', 'STREHL_GLINT_LAYER_CONSERVE': '3'}
ARMS = {'cure': {'STREHL_PYRAMID_PITS': 'two-reads'}, 'both': {'STREHL_PYRAMID_ONE_EXPOSURE': 'on', 'STREHL_SITE_LIFT_DETAIL': 'whole'}}
NUMBERS = KEPT / FOLDER['scarab-3'] / 'finish.json'
CAMERA = 'ILCE-7CR:100'
MASTER = {'today': WHOLE / 'scarab-unset/master.tiff', 'cure': WHOLE / 'scarab-cure3/master.tiff'}
blur = lambda a, s: cv2.GaussianBlur(a, (0, 0), s)
root = lambda v: np.sqrt(np.clip(v, 0, 1))
curve = lambda v: np.where(v <= .0031308, v * 12.92, 1.055 * np.maximum(v, 1e-9) ** (1 / 2.4) - .055)


def wide(name):
    return bench.Window(KEPT / FOLDER[name], pathlib.Path(BIN), R / 'store', 1).wide


def inner(name, off=256):
    w = wide(name)
    x, y, a, b = w._rect
    W, H = w._size
    l, t = (off if x else 0), (off if y else 0)
    r, q = (off if x + a < W else 0), (off if y + b < H else 0)
    w._place = [x + l, y + t, a - l - r, b - t - q]
    return w


def cut(file, y, x, h, w):
    """h x w px at y, x of the upright picture of a whole master, float32; the file is mapped."""
    import tifffile
    m = tifffile.memmap(file, mode='r')                                         # upright[r, c] = m[c, W - 1 - r]
    W = m.shape[1]
    return np.rot90(np.array(m[x:x + w, W - y - h:W - y]), 1).astype(np.float32)


def fold(name, w, switches):
    with render.held('rv ' + name, need=14):
        return bench.fold(w, HAZE | switches, filled_by=w.build, camera=None if w.about.get('noise') else CAMERA)


def finished(name, w, light, recipe=None, measured=NUMBERS):
    with render.held('rv ' + name, need=14):
        return bench.finish(w, AFTER if recipe is None else recipe, light=light, measured=measured, camera=None if w.about.get('noise') else CAMERA, filled_by=w.build).light


def his(name):
    """(corner x, y), his `both`, the cure's whole master, his mask made by the reviewed rule."""
    w = inner(name)
    x0, y0 = w.where(0, 0)
    on = np.load(HIS / f'both2-{name}.npy')
    cure = cut(MASTER['cure'], y0, x0, *w.shape)
    return w, (x0, y0), on, cure
