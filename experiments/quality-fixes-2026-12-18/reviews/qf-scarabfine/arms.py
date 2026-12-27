"""My own three arms of a window: today, the pit cure, the one-exposure rule. python -B arms.py <window> [arm ...]
Kept: the merge (camera's colours, DN) and the finished light taken back to the camera's colours (DN), three colours, over the inner place."""
from rv import *
name = sys.argv[1]
LANE = pathlib.Path('G:/strehl-work/qf-scarabfine/out')
RING = {'STREHL_GLINT_LAYER_RING': 'layer'} if name != 'dragonfly' else {}
ARMS = {'today': ({}, {}), 'cure': ({'STREHL_PYRAMID_PITS': 'two-reads'} | HAZE, {'STREHL_GLINT_LAYER_CONSERVE': '3'}), 'on': ({'STREHL_PYRAMID_ONE_EXPOSURE': 'on'}, {})}
w = inner(name)
camera = None if w.about.get('noise') else 'ILCE-7CR:100'
numbers = KEPT / FOLDER['scarab-3'] / 'finish.json' if name.startswith('scarab') else pathlib.Path(f'G:/strehl-work/qf-lostdrawing/out/numbers-{name}.json')
sub = name.split('-')[0]


def finished(a, more, record=numbers):
    return bench.finish(w, RING | more, light=a, measured=record, camera=camera, filled_by=w.build).light


kept = {}
back = R / 'out' / f'back-{sub}.npy'
for arm in sys.argv[2:] or ARMS:
    change, more = ARMS[arm]
    with render.held('review scarabfine ' + name, need=14):
        a = bench.fold(w, RECIPE[name] | change, filled_by=w.build, camera=camera)
        if not back.exists():                                                   # the master's colours to the camera's, by my own fit
            r = json.loads(numbers.read_text()) | {'restoration': 'Off', 'key': None}
            f = R / 'out' / f'numbers-{sub}-off.json'
            f.write_text(json.dumps(r))
            p = finished(a, {'STREHL_GLINT_LAYER': 'off'}, f)[::7, ::7].reshape(-1, 3).astype(float)
            q = a.light[::7, ::7].reshape(-1, 3).astype(float)
            ok = q.max(1) < 8000
            m = np.linalg.lstsq(p[ok], q[ok], rcond=None)[0]
            print('colours back, worst', np.abs(p[ok] @ m - q[ok]).max(), 'DN')
            np.save(back, m.astype(np.float32))
        f0 = bench.finish(w, RING | more, light=a, measured=numbers, camera=camera, filled_by=w.build)
        f = f0.light
    kept[arm] = (a, f0)
    np.save(R / 'out' / f'{name}-merge-{arm}.npy', a.light)
    np.save(R / 'out' / f'{name}-done-{arm}.npy', f @ np.load(back))
    np.save(R / 'out' / f'{name}-master-{arm}.npy', f)
    print(name, arm, a.light.shape, flush=True)

S = bench.stack(f'G:/strehl-work/qf-pitcard/whole/{sub}-unset/master.tiff')
for p, q in (('today', 'on'), ('cure', 'on'), ('today', 'cure')):
    if p in kept and q in kept:
        with render.held('review scarabfine price ' + name, need=14):
            r = bench.price(w, kept[p][0], kept[q][0], S=S, finished=(kept[p][1], kept[q][1]))
        print(f'==== {name}: price of {q} against {p}'); print(r, flush=True)
        r.save(str(R / 'out' / f'price-{name}-{p}-{q}.png'))
