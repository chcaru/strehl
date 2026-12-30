"""Why line 1.1 missed its made cases. A probe at the made addresses, the threads and the calm places by lot; the five things are not opened.

    WALK=walk-lots python -B why.py      after asked.py. Written: why.json.

1. The six made cases again, each laid in four ways: as line 1.1 lays it, in the box grown by 3 px with a rim of 4; over the whole square that is read, so that what stands round the box is the far plane's too; and both of
   these held by E and e whole, without the rests. If the second is found and the first is not, the surroundings of a small piece do it.
2. What blur explains: at 24 calm places by lot the height of a plane 2, 4, 8, 16 and 32 off the pair, whole and its rest. If the four blurred forms explained true blur, the rests would stand under the floor of 6 steps."""
import json

import near
import rests
from lots import W, np
from rests import calm, inner

lots = json.loads((W.HERE / 'lots.json').read_text('utf-8'))
ran = json.loads((W.HERE / 'line-1-1.json').read_text('utf-8'))['made']
out = {'made': [], 'blur': []}
tries = [v[0] for v in lots['made']]
for p, cube, slopes in near.cubes(tries):
    n, numbers = tries.index(p), near.windows[p['window']].numbers
    pair, k = [numbers.index(v) for v in p['pair']], numbers.index(ran[n]['cut from planes'][0])
    N, (x, y, a, b) = np.array((cube[pair[0]] + cube[pair[1]]) / 2), p['box']
    picture = W.before(np.s_[y - near.R:y + b + near.R, x - near.R:x + a + near.R], near.q.parts)
    laid = np.array((cube[k] + cube[k + 1]) / 2)
    laid = (laid + N) / 2 if n % 2 else laid
    i, j = (np.maximum(np.maximum(near.R - 3 - np.arange(m + 2 * near.R), np.arange(m + 2 * near.R) - near.R - m + 1 - 3), 0) for m in (b, a))
    rim = np.float32(np.clip(1 - np.hypot(i[:, None], j[None]) / 5, 0, 1))[..., None]
    r = {'case': n, 'cut from': [numbers[k], numbers[k + 1]], 'laid': 'half' if n % 2 else 'whole'}
    for what, new in (('small piece', picture + rim * (laid - picture)), ('whole square', laid)):
        E = inner(calm(new)) - inner(calm(N))
        for how, whole in (('rests', False), ('whole', True)):
            like, high, holds = rests.ask(cube, N, E, pair, whole=whole)
            best = int(like.argmax())
            r[f'{what}, {how}'] = {'likeliest': numbers[best], 'likeness': round(float(like[best]), 3), 'likeness of the plane cut from': round(float(max(like[k], like[k + 1])), 3), 'its height, times': round(float(high[k]), 2),
                                   'planes that hold it': int(holds.sum()), 'found': bool(holds.any()) and min(abs(best - k), abs(best - k - 1)) <= 2}
    out['made'].append(r)
    print(json.dumps(r), flush=True)

places = [p for n in ('blocks', 'ribs', 'streak', 'spot', 'thread') for p in lots['calm'][n]]
places = [places[int(k)] for k in np.random.default_rng([408, 9]).permutation(len(places))[:24]]
for p, cube, slopes in near.cubes(places):
    numbers = near.windows[p['window']].numbers
    pair = [numbers.index(v) for v in p['pair']]
    N = np.array((cube[pair[0]] + cube[pair[1]]) / 2)
    B, Nc, light = rests.base(N), inner(calm(N)), inner(N)
    row = {'box': p['box'], 'glint, px': p['glint, px']}
    for off in (2, 4, 8, 16, 32):
        got = [inner(calm(np.array(cube[k]))) - Nc for k in (pair[0] - off, pair[0] + off) if 0 <= k < len(cube)]
        row[off] = [[round(rests.height(e, light, slopes), 1), round(rests.height(rests.rest(e, B), light, slopes), 1)] for e in got]
    out['blur'].append(row)
for off in (2, 4, 8, 16, 32):
    v = np.array([q for r in out['blur'] for q in r[off]])
    told = {'planes asked': len(v), 'whole, middle': round(float(np.median(v[:, 0])), 1), 'rest, middle': round(float(np.median(v[:, 1])), 1), 'rest under 6 steps': int((v[:, 1] < 6).sum()), 'rest of 12 or more': int((v[:, 1] >= 12).sum())}
    out[f'{off} planes off'] = told
    print(off, 'planes off', told, flush=True)
(W.HERE / 'why.json').write_text(rests.lines(json.dumps(out, indent=1)) + '\n', 'utf-8', newline='\n')
