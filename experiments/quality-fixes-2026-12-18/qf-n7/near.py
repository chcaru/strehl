"""The near lot of line 1.1 (seed 411), the far planes of the made addresses by the rule of the rests, and the strips for the third eye.

    WALK=walk-lots python -B near.py DECK KEYS      after lots.py and eye2.py. Written: near.json, the far planes in lots.json, the strips, the key; into the scratch near-has.json.

Two lots of ten. `skin`: for blocks, ribs and thread together, 21 x 21 px, the largest of their sides, within 12 px of a glint, light and detail within a third of the middle of the three things' own. `spot`: 8 x 8 px, within 21 px.
The box grown by 24 px alone names the pair; a place where it has no voice cannot be named and the next is taken. The deck: these twenty, two calm places of the streak (seed 412), a new made address where one has no far plane, two tests."""
import json
import sys

import lots as q
import rests
from lots import W, X, Y, THINGS, cv2, d, np, windows

LOCAL, OUT = W.pathlib.Path('G:/strehl-work/qf-n7/local'), W.HERE / 'near.json'
matrix = W.t._matrix(windows['one'])
R = 3 + rests.EDGE                                                              # the box grown by 3 px, and the rim that the blurs need


def cubes(some, folder=None):
    """All planes at each place, led to the finish's light, and the steps of the finished file for one part of the cube root of the light there. With a folder the planes lie on the disk, out of the memory."""
    for name, w in windows.items():
        mine, (x0, y0) = [p for p in some if p['window'] == name], w.where(0, 0)
        shapes = [(len(w.numbers), p['box'][3] + 2 * R, p['box'][2] + 2 * R, 3) for p in mine]
        got = [np.lib.format.open_memmap(folder / f'{name}-{len(list(folder.iterdir()))}.npy', 'w+', np.float32, v) if folder else np.empty(v, np.float32) for v in shapes]
        for k in range(len(w.numbers) if mine else 0):
            light = w.planes[k]
            for p, v in zip(mine, got):
                x, y, a, b = p['box']
                v[k] = np.array(light[y - y0 - R:y - y0 + b + R, x - x0 - R:x - x0 + a + R], np.float32) @ matrix
        for p, v in zip(mine, got):
            x, y, a, b = p['box']
            c = np.s_[y - R:y + b + R, x - R:x + a + R]
            one, own = np.cbrt(np.maximum(W.before(c, q.parts), 0)), np.asarray(q.codes[c[0].start + Y:c[0].stop + Y, c[1]], np.float32) / 257
            yield p, v, np.array([max(np.polyfit(one[..., n].ravel(), own[..., n].ravel(), 1)[0], 1) for n in range(3)], np.float32)


def far(some):
    for p, cube, slopes in cubes(some):
        numbers = windows[p['window']].numbers
        p['far'] = [[numbers[k], h] for k, h in rests.far(cube, [numbers.index(n) for n in p['pair']], slopes)]


if __name__ == '__main__':
    lots = json.loads(q.OUT.read_text('utf-8'))
    new = []                                                                    # made addresses that an eye has not seen
    for k in range(6):
        for n, p in enumerate(list(lots['made'][k])):
            far([p])
            print('made', k, 'candidate', n, p['box'], p['pair'], 'far planes', len(p['far']), p['far'][:3], flush=True)
            if p['far']:
                if n:
                    new.append((k, p))
                break
            lots['made'][k].remove(p)
        else:
            sys.exit(f'no address left of made case {k}')

    own = {n: q.around(w, a - X, c - Y, b - a + 1, e - c + 1) for n, (w, a, b, c, e) in THINGS.items()}
    middle = [float(np.median([own[n][k] for n in ('blocks', 'ribs', 'thread')])) for k in range(3)]
    out, taken, kept = {}, [], {}
    for k, (lot, size, reach, like) in enumerate((('skin', 21, 12, middle), ('spot', 8, 21, own['spot']))):
        beside = cv2.erode(q.grounds['one']['glint'], np.ones((size, size), np.uint8)) <= reach
        for part in (1 / 3, 1 / 2):
            some, got, told = q.in_order([411, k], 'one', size, size, 40, own=like, some=beside, taken=taken, part=part)
            boxes = [(x - 24, y - 24, a + 48, b + 48, True) for x, y, a, b in (p['box'] for p in some)]
            small = [(*d.grown(*p['box']), False) for p in some]
            numbers, has = windows['one'].numbers, d.read(windows['one'], boxes + small) if some else ()
            ok = []
            for p, large, box in zip(some, has, has[len(some):]):
                b, times, _, _ = d.voice(large, numbers)
                p |= {'larger box': b, 'its times': times, 'small box': d.voice(box, numbers)[0], 'glint, px': q.to_glint(p)}
                if b is None:
                    continue
                n = numbers.index(b)
                p['pair'] = [b, numbers[max((v for v in (n - 1, n + 1) if 0 <= v < len(large)), key=lambda v: large[v])]]
                m = np.array([np.median(box[max(v - 1, 0):v + 2]) for v in range(len(box))])
                m[[abs(v - b) <= 12 for v in numbers]] = -1
                p['other top'] = numbers[int(m.argmax())]
                kept[f'{lot} {len(ok)}'] = large.tolist()
                ok.append(p)
                if len(ok) == 10:
                    break
            if len(ok) == 10:
                break
        taken += got
        out[lot] = {'places': ok, 'light and detail within': round(part, 2), 'px to choose from, by distance': told, 'of the lot seen': some.index(ok[-1]) + 1 if ok else 0, 'no voice in the larger box': some.index(ok[-1]) + 1 - len(ok) if ok else 0}
        far(ok)
        print(lot, {a: b for a, b in out[lot].items() if a != 'places'}, 'places', len(ok), 'with a far plane', sum(bool(p['far']) for p in ok), 'px from a glint', [p['glint, px'] for p in ok],
              'small box within 5 of the larger', sum(p['small box'] is not None and abs(p['small box'] - p['larger box']) <= 5 for p in ok), flush=True)
    if any(len(v['places']) < 7 for v in out.values()):
        sys.exit('fewer than seven places in a lot: no strip is drawn')
    streak = [int(k) for k in np.random.default_rng(412).permutation(len(lots['calm']['streak']))[:2]]
    OUT.write_text(rests.lines(json.dumps(out, indent=1)) + '\n', 'utf-8', newline='\n')
    q.OUT.write_text(rests.lines(json.dumps(lots, indent=1)) + '\n', 'utf-8', newline='\n')
    (LOCAL / 'near-has.json').write_text(json.dumps(kept), 'utf-8')

    row = lambda what, p: (what, p['window'], tuple(p['box']), p['pair'][0], [p['other top']], None)
    rows = [row(f'near {lot} {k}', p) for lot, v in out.items() for k, p in enumerate(v['places'])] + [row(f'calm streak {k}', lots['calm']['streak'][k]) for k in streak] + [row(f'made {k}', p) for k, p in new]
    _, a, b, c, e = THINGS['ribs']
    rows.append(('test, 101 offered', 'one', (a - X, c - Y, b - a + 1, e - c + 1), 101, [142], 142))
    some = [p for n in ('blocks', 'ribs', 'thread') for p in lots['calm'][n]]
    for k in np.random.default_rng([411, 9]).permutation(len(some)):            # the test with no sharp plane: a calm place whose two boxes agree, and planes 45 and more to one side of it
        p = some[int(k)]
        side = [(p['pair'][0] + 45 * s, s) for s in (-1, 1) if 17 < p['pair'][0] + 65 * s < 166]
        if side:
            rows.append(('test, none', p['window'], tuple(p['box']), side[0][0], [side[0][0] + 20 * side[0][1]], p['pair'][0]))
            break
    if len(rows) != 24 + len(new):
        sys.exit(f'{len(rows)} strips and not {24 + len(new)}')
    d.draw(rows, sys.argv[1], sys.argv[2], f'{len(rows)} strips, strip-1 to strip-{len(rows)}')
