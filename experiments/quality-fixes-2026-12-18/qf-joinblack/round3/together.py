"""The scarab's sixth arm, round 2 and the pits' cure in one picture. The engine refuses the two together (the second read weighs with every plane's own noise), so this lays it from two folds of the new joined window:
the cure's own light where its second read moved it by over half a noise, round 2's light everywhere else, a soft edge between; and the other way about, round 2's wherever its rule moved the light. The engine then finishes both. What a true fold of both would give inside a pit is not known.
    python -B together.py        writes fin/scarab/best-with-round-2.npy and best-round-2-first.npy
Check first: the light of today's best arm, handed in, must finish to that arm's own bytes."""
from scipy import ndimage as nd

from fin import *

name = 'scarab'
HAZE = {'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative-contrast'}


def fold(whose, sets):
    h = head(name, whose)
    out = OUT / name / 'fold'
    cmd = [PROGRAM, 'window', whose[name], '--on', 'processor', '--out', out, '--filled-by', h['build'], '--camera', 'ILCE-7CR:100']
    for k, v in sets.items():
        cmd += ['--set', '%s=%s' % (k, v)]
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith('STREHL_')} | {'STREHL_CACHE_DIR': str(OUT / 'cache'), 'STREHL_PYRAMID_WORKERS': '2'}
    done = subprocess.run([str(c) for c in cmd], env=env, capture_output=True, text=True, errors='replace')
    assert done.returncode == 0, done.stderr[-1500:]
    a = np.fromfile(out / 'light-processor.f32', '<f4').reshape(12, h['rect'][3], h['rect'][2])
    for f in out.glob('*.f32'):
        f.unlink()
    return a


with render.held('together', 14):
    v, _ = finish(name, KEPT[name], RING, light=fold(KEPT, PITS), tag='lit')
    d = v != arm(name, 'best')
    print('today\'s best arm, its light handed in, against its own finish: %d of %d values differ, most %.3g DN' % (d.sum(), d.size, 65535 * np.abs(v - arm(name, 'best')).max()), flush=True)
    cure, base, mine = (fold(MINE, s) for s in (PITS, HAZE, ONE | HAZE))
    noise = np.sqrt(1.78 + .404 * np.maximum(base, 0))
    acts, moved = ((np.abs(m - base) / noise).max(0) for m in (cure, mine))
    for least in (.01, .5, 1, 4):
        print('over %.4g noises: the cure moves %.2f %% of the px, round 2\'s rule %.2f %%, both %.3f %%' % (least, *(100 * m.mean() for m in (acts > least, moved > least, (acts > least) & (moved > least)))), flush=True)
    np.savez(OUT / name / 'together.npz', acts=acts.astype('f2'), moved=moved.astype('f2'))
    soft = lambda m: np.clip(nd.gaussian_filter(nd.binary_dilation(m, iterations=4).astype('f4'), 1.5), 0, 1)
    for a, w in {'best with round 2': soft(acts > .5), 'best, round 2 first': 1 - soft(moved > .5)}.items():
        v, told = finish(name, MINE[name], RING, light=w * cure + (1 - w) * mine, tag='lit')
        np.save(OUT / name / (slug(a) + '.npy'), v)
        (OUT / name / (slug(a) + '.json')).write_text(json.dumps(told, indent=1))
print('ended')
