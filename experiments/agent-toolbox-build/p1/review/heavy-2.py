"""The second look on real masters. One ticket for all.

    BENCH_PROGRAM=.. BENCH_STORE=<folder of your own with stacks.json> BENCH_LOCKS=.. python heavy-2.py count preset

count    skin gone black on two subjects: one numerator after another, one divisor after another
preset   look(preset=) on the Cyphogastra by night, off the middle, against the file of the command typed here; the same for a
         preset changed and one added in the store's own copy of the presets
"""
import contextlib, io, json, os, pathlib, sys

os.environ['OPENCV_LOG_LEVEL'] = 'ERROR'
os.environ['OPENCV_IO_MAX_IMAGE_PIXELS'] = str(2 ** 31)
import cv2
import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[4] / 'scripts'))
from bench import pace
import importlib
L = importlib.import_module("bench.look")
from bench.develop import STARTING
from bench.photograph import home
from bench import develop, look, stack

WORK = home() / 'review'
WORK.mkdir(exist_ok=True)


def quiet(f, *a, **k):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        r = f(*a, **k)
    return r, out.getvalue()


def typed(S, name, end, *extra):
    out, r = WORK / (name + end), WORK / f'{name}.json'
    out.unlink(missing_ok=True)
    r.write_text(json.dumps(dict(S.settings)), 'utf-8')
    env = {k: v for k, v in os.environ.items() if not k.startswith('STREHL_')} | {'LOCALAPPDATA': str(WORK)}
    pace.run([os.environ['BENCH_PROGRAM'], 'develop', S.master, '--recipe', r, '--seed-ground-key', '--out', out, *extra], env,
             WORK / f'{name}.log', heavy=f'review {name}')
    return out


def count():
    for name in ('cyphogastra-crossed', 'dragonfly'):
        S, _ = quiet(stack, name)
        p = develop(S)
        words = L.gone_black(p)
        shown, light = np.asarray(p.whole()).max(2), np.asarray(L._bare(p).whole()).max(2)
        H, W = shown.shape
        animal = np.zeros((H, W), bool)
        for y in range(0, H, 512):
            animal[y:y + 512] = L.cut_to(L._animal(S), (0, y), 1, (min(512, H - y), W)) > .5
        lit = light >= 8 * 257
        two, half, zero = shown <= 2 * 257, shown <= 2 * 257 + 128, shown == 0
        print(f'count {name}, light as shot at 8 of 255 or more. The look says: {" | ".join(words) or "nothing"}')
        print(f'  lit pixels: {lit.sum()} in the frame, {(lit & animal).sum()} on the bench\'s animal, which is {100 * animal.mean():.1f} % of the frame')
        for tag, gone in (('at 2 of 255 or less', two), ('at 2.5 or less (what the bench counts)', half), ('exactly black', zero)):
            f, a = int((lit & gone).sum()), int((lit & gone & animal).sum())
            print(f'  {tag}: {f} in the frame = {100 * f / lit.sum():.3f} % of the lit frame; {a} on the animal = '
                  f'{100 * a / (lit & animal).sum():.3f} % of the lit animal', flush=True)
        off = lit & two & ~animal
        s = 8
        small = cv2.resize(np.clip(light / 257 * 4, 0, 255).astype(np.uint8), (W // s, H // s), interpolation=cv2.INTER_AREA)
        im = np.dstack([small] * 3)
        m = lambda v: cv2.resize(v.astype(np.uint8) * 255, (W // s, H // s), interpolation=cv2.INTER_AREA)
        im[m(lit & two & animal) > 64] = (40, 180, 255)
        im[m(off) > 64] = (255, 120, 60)
        edge = cv2.morphologyEx(m(animal), cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8)) > 0
        im[edge] = (80, 220, 80)
        cv2.imwrite(str(WORK / f'count-{name}.png'), im)


def preset():
    S, _ = quiet(stack, 'cyphogastra-night')
    lib = json.loads(json.dumps(STARTING))
    web = lib['presets'][0]
    web['output']['settings'] |= {'quality': 71, 'resize': {'long_edge': 1600, 'filter': 'lanczos3'}}
    lib['presets'].append({'id': f'{77:032x}', 'name': 'Shop window', 'enabled': False, 'output': {'kind': 'image', 'settings': {
        'format': 'tiff', 'color_space': 'srgb', 'hdr': False, 'quality': 100, 'resize': {'long_edge': 3000, 'filter': 'mitchell'},
        'sharpen': {'amount': .8, 'radius_px': .9, 'threshold': .01}}}})
    W, H = S.size
    at = [(int(W * .31), int(H * .23)), (int(W * .71), int(H * .77))]
    for tag, what, name in (('as the desktop begins', STARTING, 'Web'), ('changed by its person', lib, 'Web'), ('added by its person', lib, 'Shop window')):
        file = home() / f'library-{tag.split()[0]}.json'
        file.write_text(json.dumps(what), 'utf-8')
        S.entry['presets'] = file.name
        end = '.jpg' if name == 'Web' else '.tiff'
        ref = np.rot90(cv2.imdecode(np.fromfile(typed(S, 'typed-' + tag.split()[0], end, '--export-presets', file, '--preset', name), np.uint8),
                                    cv2.IMREAD_UNCHANGED)[..., ::-1], S.turn)
        h, said = quiet(look, S, at=at, size=300, preset=name)
        k = ref.shape[1] / W
        worst = 0
        for (x, y), arrays in zip(at, h.arrays):
            a = arrays[0]
            u, v = int((x + .5) * k), int((y + .5) * k)
            tries = [(int((a.astype(int) != ref[v - 150 + j:v + 150 + j, u - 150 + i:u + 150 + i].astype(int) * (257 if a.dtype != ref.dtype else 1)).sum()), i, j)
                     for i in (-1, 0, 1) for j in (-1, 0, 1)]
            print(f'preset {name}, {tag}: file {ref.shape[1]} x {ref.shape[0]}; at {x}, {y}: {min(tries)[0]} of {a.size} values differ '
                  f'(offset {min(tries)[1:]}); next best offset {sorted(tries)[1][0]}', flush=True)
        print('   ', said.splitlines()[0][:420], '\n   ', said.splitlines()[1][:260], '|', h.kinds)
    try:
        look(S, at=at[0], size=300, preset='Print shop')
    except Exception as e:
        print('  a preset that is not there:', type(e).__name__, str(e)[:200])


if __name__ == '__main__':
    with pace.held('review second look'):
        for name in sys.argv[1:]:
            globals()[name]()
