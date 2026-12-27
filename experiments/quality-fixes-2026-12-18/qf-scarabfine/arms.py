"""The arms, each the engine's own fold or finish of a kept window: python -B arms.py <window> <arm> ...   ('post' or 'merge': all of a kind)

A merge arm keeps its merge ('m-') and, finished as today, 'f-'. A post arm finishes today's merge otherwise. Kept on G: as the camera's
green, DN, float32, over the whole window; the edge that is not true is NaN. RGB is kept where RGB says so."""
from common import *
from bench import render

HAZE = {'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative-contrast'}
LAYER = {'STREHL_GLINT_LAYER_RING': 'layer'}
RECIPE = {'scarab-1': HAZE, 'scarab-2': HAZE, 'scarab-3': HAZE, 'beetle': HAZE, 'dragonfly': {}}      # what 'unset' was rendered by
RING = {n: ({} if n == 'dragonfly' else LAYER) for n in RECIPE}
SCARAB = KEPT / WINDOWS['scarab-3'][0] / 'finish.json'                          # the numbers of the scarab's whole picture under today's recipe
OLD = pathlib.Path('G:/strehl-work/qf-lostdrawing/out')                         # read only: numbers of the other two, by a fit
NUMBERS = {n: (SCARAB if n.startswith('scarab') else OLD / f'numbers-{n}.json') for n in RECIPE}
CAMERA = 'ILCE-7CR:100'

MERGE = {'today': ({}, {}), 'no haze rule': ({'STREHL_PYRAMID_COARSE_EVIDENCE': None}, {}), 'one exposure': ({'STREHL_PYRAMID_ONE_EXPOSURE': 'on'}, {}),
         'pits': ({'STREHL_PYRAMID_PITS': 'two-reads', 'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative-contrast'}, {}),
         'no clamp': ({}, {'without': 'clamp'}), 'no gate': ({}, {'without': 'gate'}), 'no lift': ({}, {'without': 'lift'}),
         'no noise': ({}, {'without': 'noise'})}
OFF = 'no restoration'
POST = {'finished today': {}, OFF: {}, 'no glint layer': {'STREHL_GLINT_LAYER': 'off'}, 'neither': {'STREHL_GLINT_LAYER': 'off'},
        'no noise gate': {'STREHL_RESTORE_NOISE_GATE': 'off'}, 'layer restored whole': {'STREHL_GLINT_LAYER_RESTORE': 'on'},
        'glint caps 64': {'STREHL_GLINT_LAYER_SPLIT_CAP': '64', 'STREHL_RESTORE_GLINTS_CAP': '64'}, 'ring lowpass': {'STREHL_GLINT_LAYER_RING': 'lowpass'},
        'restore cap 64': {'STREHL_RESTORE_GLINTS_CAP': '64'}, 'split cap 64': {'STREHL_GLINT_LAYER_SPLIT_CAP': '64'},
        'glint caps 8': {'STREHL_GLINT_LAYER_SPLIT_CAP': '8', 'STREHL_RESTORE_GLINTS_CAP': '8'}, 'glint caps 16': {'STREHL_GLINT_LAYER_SPLIT_CAP': '16', 'STREHL_RESTORE_GLINTS_CAP': '16'},
        'core 4': {'STREHL_GLINT_LAYER_CORE': '4'}, 'core 2': {'STREHL_GLINT_LAYER_CORE': '2'}, 'radius 8': {'STREHL_GLINT_LAYER_RADIUS': '8'},
        'conserve 3': {'STREHL_GLINT_LAYER_CONSERVE': '3'}, 'conserve off': {'STREHL_GLINT_LAYER_CONSERVE': '0'}, 'spare lines': {'STREHL_GLINT_LAYER_SPARE': 'vouched'}}
RGB = ('finished today', 'pits, finished', 'one exposure, finished')
slug = lambda s: s.replace(', ', '-').replace(' ', '-')
path = lambda n, arm, end='.npy': G / 'out' / f'arm-{n}-{slug(arm)}{end}'


def record(name, off=False):
    f = NUMBERS[name]
    if off:
        r = json.loads(f.read_text()) | {'restoration': 'Off', 'key': None}
        f = G / 'out' / f'numbers-{name}-off.json'
        f.write_text(json.dumps(r))
    return f


def place(name, off):
    """The window less `off` px on each side: the bench refuses a finish nearer than 256 to a cut edge."""
    w = window(name); x, y, a, b = w._rect; W, H = w._size
    l, t = (off if x else 0), (off if y else 0); r, q = (off if x + a < W else 0), (off if y + b < H else 0)
    w._place = [x + l, y + t, a - l - r, b - t - q]
    return w


def full(name, a, w):
    """Laid over the whole window again, NaN round it."""
    v = window(name); (x0, y0), (x, y) = v.where(0, 0), w.where(0, 0)
    out = np.full((*v.shape, *a.shape[2:]), np.nan, np.float32); out[y - y0:y - y0 + a.shape[0], x - x0:x - x0 + a.shape[1]] = a
    return out


def camera(name):
    """The master's colours to the camera's green: by the engine's own finish with neither layer nor restoration, exact."""
    return np.load(G / 'out' / f'back-{name.split("-")[0]}.npy')


def finished(name, w, light, recipe, off=False):
    old = '' if w.about.get('noise') else CAMERA
    with render.held('scarabfine ' + name, need=14):
        return bench.finish(w, recipe, light=light, measured=record(name, off), camera=old or None, filled_by=w.build).light


if __name__ == '__main__':
    name, asked = sys.argv[1], sys.argv[2:]
    asked = [a for q in asked for a in {'post': list(POST), 'merge': list(MERGE)}.get(q, [q])]
    w = place(name, 256)
    today = path(name, 'm-today-rgb')
    for arm in asked:
        if arm in MERGE:
            change, more = MERGE[arm]
            recipe = {k: v for k, v in (RECIPE[name] | change).items() if v is not None}
            with render.held('scarabfine ' + name, need=14):
                a = bench.fold(w, recipe, filled_by=w.build, camera=None if w.about.get('noise') else CAMERA, **more)
            np.save(path(name, 'm-' + arm), full(name, a.light[..., 1], w))
            if arm == 'today':
                np.save(today, a.light)
            if arm != 'no clamp':
                f = finished(name, w, a, RING[name] | ({'STREHL_GLINT_LAYER_CONSERVE': '3'} if arm == 'pits' else {}))
                if arm == 'today' and not (G / 'out' / f'back-{name.split("-")[0]}.npy').exists():
                    plain = finished(name, w, a, {'STREHL_GLINT_LAYER': 'off'}, off=True)
                    s = np.s_[::7, ::7]; m, left, *_ = np.linalg.lstsq(plain[s].reshape(-1, 3).astype(float), a.light[s].reshape(-1, 3).astype(float), rcond=None)
                    print('colours back: worst', float(np.abs(plain[s].reshape(-1, 3) @ m - a.light[s].reshape(-1, 3)).max()), 'DN')
                    np.save(G / 'out' / f'back-{name.split("-")[0]}.npy', m.astype(np.float32))
                np.save(path(name, 'f-' + arm), full(name, f @ camera(name)[:, 1], w))
                np.save(path(name, 'f-' + arm + '-rgb'), f)
        else:
            f = finished(name, w, np.load(today), RING[name] | POST[arm], off=arm in (OFF, 'neither'))
            np.save(path(name, 'p-' + arm), full(name, f @ camera(name)[:, 1], w))
        print(name, arm, 'done', flush=True)
