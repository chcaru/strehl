"""Line 1.2: the doubles, a calm and a made place for each of the five and a second pair for the streak.   WALK=walk-lots python -B doubles.py   Written: doubles.json, and a sheet into the scratch.

They come from the addresses whose planes a reader has passed, 120 px or more apart. Each thing takes those that come nearest to it in light, fine detail and distance from a glint. How near is told: the sum of
the three ratios, each as a power of two (0: the same; 1: one of the three is twice or half). Which of two is the calm one is by lot (seed 402); its largest piece outside both shots must be under the middle of all
that were asked, and if it is not and the other's is, they change places."""
import itertools
import json

import lots as q
import rests
import steps as s
from lots import THINGS, W, X, Y, cv2, grounds, np

s.OFF, N, LOCAL = 49, 120, W.pathlib.Path('G:/strehl-work/qf-n7/local')
blur = lambda v: cv2.GaussianBlur(np.float32(v), (0, 0), 1.5)
FLAT = float(np.quantile(grounds['one']['fine'], .25))
square = lambda box: (box[0] + box[2] // 2 - N // 2 + s.BOX, box[1] + box[3] // 2 - N // 2 + s.BOX, N - 2 * s.BOX, N - 2 * s.BOX)
mid = lambda box: np.array([box[0] + box[2] / 2, box[1] + box[3] / 2])


def figures(name, box):
    g, (x0, y0) = grounds[name], grounds[name]['corner']
    i, j = box[1] + box[3] // 2 - N // 2 - y0, box[0] + box[2] // 2 - N // 2 - x0
    c, own = np.s_[i:i + N, j:j + N], np.s_[box[1] - y0:box[1] - y0 + box[3], box[0] - x0:box[0] - x0 + box[2]]
    return {'light': float(g['light'][c].mean()), 'detail': float(np.sqrt(g['fine'][c].mean())), 'flat': float((g['fine'][c] < FLAT).mean()), 'over white': float((g['glint'][c] == 0).mean()),
            'glint, px': float(g['glint'][own].min()), 'black': float(g['black'][c].mean())}


def piece(name, box, pair):
    """The px of the largest piece of the finished square outside the range of both shots within 2 px, all blurred by 1.5 px."""
    b = square(box)
    a, e = (blur(np.float32(s.through(s.plane(name, b, n), b)) / 257) for n in pair)
    own, k = blur(np.float32(s.shown(b)) / 257), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    out = ((own > cv2.dilate(np.maximum(a, e), k)) | (own < cv2.erode(np.minimum(a, e), k))).any(-1)
    n, _, stat, _ = cv2.connectedComponentsWithStats(np.uint8(out), connectivity=8)
    return int(stat[1:, 4].max()) if n > 1 else 0


far = lambda a, b: float(abs(np.log2(a['light'] / b['light'])) + abs(np.log2(a['detail'] / b['detail'])) + abs(np.log2((a['glint, px'] + 4) / (b['glint, px'] + 4))))

if __name__ == '__main__':
    lots, near = (json.loads((W.HERE / f).read_text('utf-8')) for f in ('lots.json', 'near.json'))
    two, three = (json.loads((LOCAL / f'pairs-{n}.json').read_text('utf-8')) for n in (2, 3))
    pool = [(f'made {k}', v[0], None) for k, v in enumerate(lots['made']) if two['made'].get(str(k), three['made'].get(str(k), {})).get('ok')]
    pool += [(f'calm {n}', lots['calm'][n.split()[0]][int(n.split()[1])], None) for t in (two, three) for n, r in t['calm'].items() if r['ok']]
    pool += [(f'near {n}', near[n.split()[0]]['places'][int(n.split()[1])], r['pair']) for n, r in three['near'].items() if r['pair']]
    all_ = []
    for name, p, pair in pool:
        g, m = grounds[p['window']], mid(p['box'])
        x0, y0 = g['corner']
        if any(p['window'] == o['window'] and np.hypot(*(m - mid(o['box']))) < 2 for o in all_):
            continue
        r = {'from': name, 'window': p['window'], 'box': p['box'], 'planes': pair or p['pair'], 'px from a cut edge': round(float(g['edge'][int(m[1]) - y0, int(m[0]) - x0])), 'px from fills, mends and discs': round(float(g['busy'][int(m[1]) - y0, int(m[0]) - x0]))}
        r |= figures(p['window'], p['box'])
        r['piece, px'] = piece(p['window'], p['box'], r['planes'])
        all_.append(r)
    middle = float(np.median([r['piece, px'] for r in all_]))
    print('addresses that an eye has passed', len(all_), '; in window two', [r['from'] for r in all_ if r['window'] == 'two'], '; middle of the largest pieces', middle, flush=True)
    own = {n: figures(w, (a - X, c - Y, b - a + 1, e - c + 1)) for n, (w, a, b, c, e) in THINGS.items()}

    # the streak first, on the rim, for there are fewest; then, of the rest, the choice whose sum of distances is the least, all 120 px apart
    clear = lambda a, b: a['window'] != b['window'] or np.hypot(*(mid(a['box']) - mid(b['box']))) >= N
    rim = sorted((r for r in all_ if r['window'] == 'two'), key=lambda r: far(r, own['streak']))
    got = {'streak': []}
    for r in rim:
        if len(got['streak']) < 4 and all(clear(r, o) for o in got['streak']):
            got['streak'].append(r)
    rest, names, best = [r for r in all_ if r['window'] == 'one'], [n for n in THINGS if n != 'streak'], None
    choice = {n: sorted(rest, key=lambda r: far(r, own[n]))[:16] for n in names}

    def seek(k, some, total):
        global best
        if best is not None and total >= best[0]:
            return
        if k == len(names):
            best = (total, dict(zip(names, some)))
            return
        for a, b in itertools.combinations(choice[names[k]], 2):
            taken = [o for v in some for o in v]
            if min(a['piece, px'], b['piece, px']) <= middle and clear(a, b) and all(clear(a, o) and clear(b, o) for o in taken):
                seek(k + 1, [*some, [a, b]], total + far(a, own[names[k]]) + far(b, own[names[k]]))
    seek(0, [], 0.)
    if best is None:
        raise SystemExit('no choice keeps eight places 120 px apart')
    got |= best[1]
    third, taken = got['streak'][2:3], [r for n, v in got.items() for r in (v[:2] if n == 'streak' else v)]     # the rim gives three addresses: the third is the sixth made one
    sixth = min((r for r in rest if r['piece, px'] <= middle and all(clear(r, o) for o in taken)), key=lambda r: min(far(r, o) for o in own.values()))
    got['streak'] = got['streak'][:2]
    rng, out = np.random.default_rng(402), []
    for n in THINGS:
        v = [got[n][int(k)] for k in rng.permutation(len(got[n]))]
        half = len(v) // 2
        for a, b in zip(v[:half], v[half:]):
            turned = a['piece, px'] > middle >= b['piece, px']
            a, b = (b, a) if turned else (a, b)
            out += [{'double of': n, 'role': role, 'far': round(far(r, own[n]), 2), **r, 'changed places': turned} for role, r in (('calm', a), ('made', b))]
    out += [{'double of': 'streak, a third on the rim', 'role': 'made', 'far': round(far(r, own['streak']), 2), **r, 'changed places': False} for r in third]
    out.append({'double of': 'none on the rim is left: the nearest to any of the five', 'role': 'calm', 'far': round(min(far(sixth, o) for o in own.values()), 2), **sixth, 'changed places': False})
    order = lambda role, f: round(float(np.mean([(r[f] > v[f]) + .5 * (r[f] == v[f]) for r in out if r['role'] == role for v in own.values()])), 2)
    told = {f: {role: order(role, f) for role in ('calm', 'made')} for f in ('light', 'detail', 'flat', 'over white')}
    for r in out:
        print({k: round(v, 4) if isinstance(v, float) else v for k, v in r.items()}, flush=True)
    print('order against the five (.35 to .65 is asked)', told)
    short = lambda v: {n: short(o) for n, o in v.items()} if isinstance(v, dict) else [short(o) for o in v] if isinstance(v, (list, tuple)) else round(v, 5) if isinstance(v, float) else v
    (W.HERE / 'doubles.json').write_text(rests.lines(json.dumps(short({'the five': own, 'middle of the largest pieces, px': middle, 'order against the five': told, 'doubles': out}), indent=1)) + '\n', 'utf-8', newline='\n')
    import cards
    s.OFF = 49
    cells = [cards.cell(cards.codes8(s.shown(square(r['box']))), r['box'], N, f"{k} {r['double of'][:9]} {r['role']}") for k, r in enumerate(out)]
    (LOCAL / 'sheets').mkdir(exist_ok=True)
    cv2.imwrite(str(LOCAL / 'sheets/doubles.png'), cards.page(cells, 4, -(-len(cells) // 4))[..., ::-1])
