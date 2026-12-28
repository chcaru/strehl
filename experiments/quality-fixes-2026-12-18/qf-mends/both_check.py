"""The seven lines for the file with both changes, on finished pictures: python -B both_check.py WHICH one-two | lights | specks | grid | hairs | nearer | control"""
import ast
from touched import *                                                           # noqa: F403
from colours import STEP, fell, height_of, joined, lines, search, wide, ring_, far_ as disc_  # noqa: F401
S_ = __import__('bench.stripes', fromlist=['without'])
from choose import GIVE_WAY, HOLD, LAST, OWN
STRIPES = HERE.parent / 'qf-stripes'
OLDER = 'G:/strehl-work/qf-stripes/final/green-scarab-a2-no-grid-CANDIDATE-before-specks-2.tif'     # from before 19 of the 31 were put back


def taken(file_, names, space):
    """Some names out of a script of the lane before, which cannot be imported beside this one's."""
    tree = ast.parse((STRIPES / file_).read_text('utf-8'))
    tree.body = [n for n in tree.body if getattr(n, 'name', None) in names or isinstance(n, ast.Assign) and getattr(n.targets[0], 'id', None) in names]
    exec(compile(tree, file_, 'exec'), space)
    return [space[n] for n in names]


SPECKS, = taken('candidate.py', ['SPECKS'], {})
reviewers, = taken('check.py', ['reviewers'], {'T': __import__('bench.stripes', fromlist=['ph']), 'np': np, 'cv2': cv2, 'pathlib': pathlib})


def compared(new, was, on, most_at=False):
    """How many of the px `on` are not the same, and by how much at most, in steps of 255."""
    n, most, at = 0, 0, None
    for y in range(0, len(on), 512):
        s = np.s_[y:y + 512]
        d = np.abs(np.asarray(new[s], np.int32) - was[s]).max(2) * on[s]
        n += int((d > 0).sum())
        if d.max() > most:
            most, (i, j) = int(d.max()), np.unravel_index(d.argmax(), d.shape)
            at = (int(j), int(i) + y - Y)
    return f'{n} of {int(on.sum())} px differ, by {most / STEP:.3f} of 255 at most, at {at}'


def one_two(which):
    """Lines 1, 2 and 5, each with what must fail it."""
    grid, mend, who, rows = touched()
    a, b = far(grid) <= REACH, far(mend) <= REACH
    old, new, nogrid, own, third = (file(q) for q in ('newer', which, 'nogrid', 'grid', 'candidate-3'))
    planted = np.array(new)
    i = 5000
    j = int(np.nonzero(~a[i] & ~b[i])[0][1000])
    planted[i, j, 1] += 1
    print('1. beyond both:', compared(new, old, ~a & ~b), '| with one px planted:', compared(planted, old, ~a & ~b))
    del planted
    print('2. grid alone, against the candidate without the grid:', compared(new, nogrid, a & ~b))
    print('   grid alone, against the grid change laid over the newer final:', compared(new, own, a & ~b), '| the third candidate in its place:', compared(third, nogrid, a & ~b))
    print('   mends alone, against the third candidate:', compared(new, third, b & ~a), '| the candidate without the grid in its place:', compared(nogrid, third, b & ~a))
    both = a & b
    print('   within the reach of both:', int(both.sum()), 'px; against the stand-in:', compared(new, file('stitch'), both), '; over the whole picture:', compared(new, file('stitch'), both | True))
    for name, v in (('new', new), ('the candidate without the grid', nogrid)):
        lit = gone = 0
        for y in range(0, len(old), 512):
            p, q = np.asarray(old[y:y + 512]).max(2), np.asarray(v[y:y + 512]).max(2)
            lit, gone = lit + int(((p == 0) & (q > 0)).sum()), gone + int(((p > 0) & (q == 0)).sum())
        print('5. black in the newer final and lit in', name, lit, '; lit there and black here', gone)


def heights(v, x, y, h=8):
    """The best of each colour within 1 px, steps of 255 over the ring; x, y in the frame of `through`."""
    return wide(height_of(np.asarray(v[y - h:y + h + 1, x - h:x + h + 1], np.float32) / STEP))[h, h]


def specks(which):
    """Line 4, second half: the 31 specks and the ten discs, colour by colour. A colour counts that stands 4 steps or more in the newer final; it keeps its light at four fifths."""
    old, new, nogrid, third = (file(q) for q in ('newer', which, 'nogrid', 'candidate-3'))
    before = tifffile.imread(OLDER)[:, X:X + old.shape[1]]
    ten = [('disc', x, y + Y) for v in HOLD.values() for x, y, r in v if (x, y, r) not in OWN] + [('disc', LAST[0], LAST[1] + Y)] + [('new disc', q[0], q[1] + Y) for q in GIVE_WAY]
    out, failed, older = [], [], 0
    for kind, x, y in [('speck', q[0] - X, q[1]) for q in SPECKS] + ten:
        c = np.s_[y - 3:y + 4, x - 3:x + 4]                                     # its middle: the px that stands highest of all near the place that was written down
        a = height_of(np.asarray(old[y - 12:y + 13, x - 12:x + 13], np.float32) / STEP)[9:16, 9:16]
        i, j, _ = np.unravel_index(a.argmax(), a.shape)
        u, w = (x, y) if kind == 'disc' else (x + int(j) - 3, y + int(i) - 3)
        h = [heights(v, u, w) for v in (old, nogrid, third, new, before)]
        low = [bool(((q < .8 * h[0]) & (h[0] >= 4)).any()) for q in h]
        out.append({'kind': kind, 'x': u, 'y': w - Y, 'newer, no grid, third, new': [[round(float(e)) for e in q] for q in h[:4]], 'fell': low[3]})
        failed += [out[-1]] * low[3]
        older += low[4] and kind == 'speck'
        print(kind, u, w - Y, *out[-1]['newer, no grid, third, new'], f'FELL {h[0].round(1)} {h[3].round(1)}; the px itself {(old[w, u] / STEP).round(1)} {(new[w, u] / STEP).round(1)}' if low[3] else '', '(the older try too)' if low[4] else '')
    print('4. of', len(out), 'fell', len(failed), '| of the 31 in the older try without the grid:', older)
    return out


def lights(which):
    """Line 4, first half: every light of one colour that fell against the newer final; those that lie where the new file is the third candidate were judged one by one before."""
    old, new, third, own = (file(q) for q in ('newer', which, 'candidate-3', 'grid'))
    out = joined(fell(old, new))
    new_ones = []
    for r in out:
        c = np.s_[r['y'] - 7:r['y'] + 8, r['x'] - 7:r['x'] + 8]
        same = [int(np.abs(np.asarray(new[c], np.int32) - v[c]).max()) <= STEP / 2 for v in (third, own)]
        off = [S_.without((np.asarray(v[c], np.float32) / 65535) ** 1.1).clip(0, 1) ** (1 / 1.1) * 255 for v in (old, new)]
        off = [wide(height_of(v))[7, 7] for v in off]                           # the same heights with the grid taken off both
        r['off the grid'] = {k: [round(float(v['rgb'.index(k)]), 1) for v in off] for k in r['fell']}
        r['point'] = any(a >= 4 and b < .8 * a for a, b in r['off the grid'].values())
        r['where'] = 'a mend, as in the third candidate' if same[0] else 'the grid change alone' if same[1] else 'both'
        if not same[0]:
            new_ones.append(r)
    print('places', len(out), {k: sum(r['where'] == k for r in out) for k in {r['where'] for r in out}})
    print('of', len(new_ones), 'beside the mends that were judged before, with the grid taken off both still fell:', sum(r['point'] for r in new_ones))
    h, big, tiles = 10, 6, []
    shot = file('shots-whole')
    for n, r in enumerate(sorted(new_ones, key=lambda r: -max(a - b for a, b in r['fell'].values()))):
        c = np.s_[r['y'] - h:r['y'] + h + 1, r['x'] - h:r['x'] + h + 1]
        a = [np.asarray(v[c], np.float32) / STEP for v in (old, file('nogrid'), third, new, shot)]
        k = 'rgb'.index(max(r['fell'], key=lambda q: r['fell'][q][0] - r['fell'][q][1]))
        lift = min(3., 215 / max(float(np.percentile(a[0], 98)), 1))
        lo, hi = np.percentile(np.stack(a[:4])[..., k], [2, 99])
        a = [q * lift for q in a] + [np.repeat(np.clip((q[..., k] - lo) / max(hi - lo, 1) * 235, 0, 255)[..., None], 3, 2) for q in (a[0], a[3])]
        t = np.hstack([np.pad(np.uint8(np.clip(q, 0, 255)).repeat(big, 0).repeat(big, 1), ((15, 2), (1, 1), (0, 0))) for q in a])
        cv2.putText(t, f'{n}: {r["x"]},{r["y"] - Y} {json.dumps(r["fell"])} {"POINT" if r["point"] else ""} {json.dumps(r["off the grid"])}  newer, no grid, third, new, shot; that colour: newer, new', (2, 11), 0, .4, (255,) * 3, 1, cv2.LINE_AA)
        tiles.append(t)
        if r['point']:
            print(n, r['x'], r['y'] - Y, r['fell'], 'off the grid', r['off the grid'], r['where'])
    for f in OUT.glob(f'both-fell-{which}-*.png'):
        f.unlink()
    for at in range(0, len(tiles), 16):
        cv2.imwrite(str(OUT / f'both-fell-{which}-{at // 16}.png'), np.vstack(tiles[at:at + 16])[..., ::-1])
    (OUT / 'both-lights.json').write_text(json.dumps(new_ones, default=float))
    search('both-places', only=[{'x': r['x'], 'y': r['y'], 'fell': r['fell']} for r in new_ones], new=new)
    return new_ones


def added(which):
    """The other way round, after the reviewer's u13: lights of one colour, 10 steps or more, of which the newer final holds under half, and which are not the third candidate's."""
    grid, _, _, _ = touched()
    old, new, third = file('newer'), file(which), file('candidate-3')
    out = []
    for r in joined(fell(new, old, least=10., kept=.5)):
        c = np.s_[r['y'] - 7:r['y'] + 8, r['x'] - 7:r['x'] + 8]
        if grid[c].any() and int(np.abs(np.asarray(new[c], np.int32) - third[c]).max()) > STEP / 2:
            out.append((r['x'], r['y'] - Y, {k: v[::-1] for k, v in r['fell'].items()}))
    print('added where the grid was, newer and new:', len(out), out)
    return out


def control(which, seed=122822):
    """20 points of one colour wiped by hand, 10 in the mends and 10 at the places of the grid change; and five lines rubbed out."""
    grid, mend, who, rows = touched()
    old, new, lot = file('newer'), np.array(file(which)), np.random.default_rng(seed)
    found = []
    for m, many in ((mend, 10), (grid, 10)):
        n, lab, box, _ = cv2.connectedComponentsWithStats(cv2.dilate(m.astype(np.uint8), np.ones((5, 5), np.uint8)))
        have = 0
        for i in lot.permutation(np.arange(1, n)):
            x, y, w, h, _ = (int(v) for v in box[i])
            s = np.s_[y - 14:y + h + 14, x - 14:x + w + 14]
            a, b = (height_of(np.asarray(v[s], np.float32) / STEP) for v in (old, new))
            good = (a >= 4) & (a <= 20) & (a == wide(a)) & (b >= .9 * a) & (lab[s] == i)[..., None]
            good[:14], good[-14:], good[:, :14], good[:, -14:] = 0, 0, 0, 0
            at = np.argwhere(good)
            if len(at) and have < many:
                p, q, k = at[lot.integers(len(at))]
                found.append((int(q) + s[1].start, int(p) + s[0].start, int(k), round(float(a[p, q, k]), 1)))
                have += 1
    for x, y, k, _ in found:
        c = np.s_[y - 6:y + 7, x - 6:x + 7]
        a = np.asarray(new[c][..., k], np.float32)
        soft = np.clip((3.4 - disc_) / 2 + .5, 0, 1)
        new[c + (k,)] = (a + soft * (np.minimum(a, a[ring_].mean()) - a)).astype(np.uint16)
    named = fell(old, new)
    hit = [any(k == g[2] and np.hypot(x - g[0], y - g[1]) < 3 for g in named) for x, y, k, _ in found]
    print('4. wiped in one colour', len(found), 'named', sum(hit), 'not named', [f for f, h in zip(found, hit) if not h])


def grid_count(which):
    """Line 6, the grid: by the call and by the first reader's rule."""
    from bench import stripes
    from both import NOGRID_TIF
    folder = {'both': G / 'both'}.get(which)
    files = {'newer': FINAL, 'no grid': NOGRID_TIF} | ({'new': next(folder.glob('*.tif'))} if folder else {})
    for name, f in files.items():
        n, r = stripes(f), reviewers(f)
        print('6.', name, 'the call', n.count, [(c['x'] - X, c['y'] - Y) for c in n.cells], '; the first reader\'s rule', len(r), sorted((x - X, y - Y) for x, y, _ in r) if len(r) < 12 else '', flush=True)
    del n


def nearer(which):
    """Line 7: each mend's distance from its shot through the whole finish: newer final, third candidate, new file."""
    _, _, who, rows = touched()
    old, third, new, shot = (file(q) for q in ('newer', 'candidate-3', which, 'shots-whole'))
    from check import cut, far_from
    out = []
    for n, r in enumerate(rows):
        c = cut(who, n)
        out.append((r['x'], r['y'], *(round(far_from(a[c], shot[c], who[c] == n), 3) for a in (old, third, new))))
    more = sorted((q for q in out if q[4] > q[3]), key=lambda q: q[3] - q[4])
    print('7. mends', len(out), '; the same distance as in the third candidate', sum(q[3] == q[4] for q in out), '; farther', more, '; nearer', [q for q in out if q[4] < q[3]])
    print('   not nearer than the newer final:', [q for q in out if q[4] >= q[2]], '| the newer final in its place: farther than the third candidate at', sum(q[2] > q[3] for q in out))
    return out


def hairs(which, seed=5, both_have=False):
    """Line 6, the hairs: every line of 4 px or more of which a colour keeps under seven tenths; those of the mends were judged before. And five lines of 9 px or more rubbed out by hand."""
    old, new, third = file('newer'), file(which), file('candidate-3')
    out = lines(which)
    fresh = []
    for r in out:
        c = np.s_[r['y'] + Y - 9:r['y'] + Y + 10, r['x'] - 9:r['x'] + 10]
        if int(np.abs(np.asarray(new[c], np.int32) - third[c]).max()) > STEP / 2:
            fresh.append(r)
    print('6. of these beside the mends that were judged before:', len(fresh))
    tiles = []
    for n, r in enumerate(sorted(fresh, key=lambda r: -r['px'])):
        c = np.s_[r['y'] + Y - 16:r['y'] + Y + 17, r['x'] - 16:r['x'] + 17]
        v = [np.asarray(a[c], np.float32) / STEP for a in (old, new)]
        k = 'rgb'.index(r['colour'])
        lo, hi = np.percentile(v[0][..., k], [2, 99])
        v += [np.repeat(np.clip((q[..., k] - lo) / max(hi - lo, 1) * 235, 0, 255)[..., None], 3, 2) for q in v]
        lift = min(3., 215 / max(float(np.percentile(v[0], 98)), 1))
        t = np.hstack([np.pad(np.uint8(np.clip(q * (lift if z < 2 else 1), 0, 255)).repeat(4, 0).repeat(4, 1), ((14, 2), (1, 1), (0, 0))) for z, q in enumerate(v)])
        cv2.putText(t, f'{n}: {r["x"]},{r["y"]} {r["colour"]} {r["px"]} px {r["newer, candidate, shot"][:2]} newer, new; that colour', (2, 11), 0, .4, (255,) * 3, 1, cv2.LINE_AA)
        tiles.append(t)
    for f in OUT.glob('both-lines-*.png'):
        f.unlink()
    for at in range(0, len(tiles), 45):
        some = tiles[at:at + 45]
        some += [some[0] * 0] * (-len(some) % 3)
        cv2.imwrite(str(OUT / f'both-lines-{at // 45}.png'), np.vstack([np.hstack(some[k:k + 3]) for k in range(0, len(some), 3)])[..., ::-1])
    lot, rubbed, v = np.random.default_rng(seed), [], np.array(new)
    some = long_lines(which)
    if both_have:                                                               # the search asks only for lines that the newer final has: a line that a mend brought back is none of them
        there = long_lines('newer')
        some = [p for p in some if any(np.hypot(p[0] - q[0], p[1] - q[1]) < 4 for q in there)]
    for i in lot.permutation(len(some))[:5]:
        x, y = some[i]
        c = np.s_[y + Y - 12:y + Y + 13, x - 12:x + 13]
        a = np.asarray(v[c], np.float32)
        i_, j_ = np.mgrid[-12:13, -12:13]
        soft = np.clip((9 - np.hypot(i_, j_)) / 2 + .5, 0, 1)[..., None]
        v[c] = (a + soft * (cv2.erode(cv2.GaussianBlur(a, (0, 0), 1), np.ones((7, 7), np.uint8)) - a)).astype(np.uint16)
        rubbed.append((x, y))
    named = lines(which, new=v)
    hit = [any(np.hypot(x - g['x'], y - g['y']) < 10 for g in named) and not any(np.hypot(x - g['x'], y - g['y']) < 10 for g in out) for x, y in rubbed]
    print('6. lines rubbed out by hand', [(int(x), int(y)) for x, y in rubbed], 'named', sum(hit), 'of', len(hit), '; near a line that was named before the rubbing', [(int(x), int(y)) for x, y in rubbed if any(np.hypot(x - g['x'], y - g['y']) < 10 for g in out)],
          '; not named', [(int(x), int(y), [(g['x'], g['y']) for g in named if np.hypot(x - g['x'], y - g['y']) < 16]) for (x, y), h in zip(rubbed, hit) if not h])
    return fresh


def long_lines(which, least=8., long=9):
    """Middles of lines that stand well in the new file, for the control alone: a bright narrow ridge of a slim box."""
    grid, mend, _, _ = touched()
    new, out = file(which), []
    n, lab, box, _ = cv2.connectedComponentsWithStats((grid | mend).astype(np.uint8))
    for x, y, w, h, _ in box[1:]:
        s = np.s_[max(y - 14, 0):y + h + 14, max(x - 14, 0):x + w + 14]
        a = np.asarray(new[s], np.float32).max(2) / STEP
        top = a - cv2.morphologyEx(a, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
        k, l, st, mid = cv2.connectedComponentsWithStats((top > 14).astype(np.uint8), connectivity=8)
        for q in range(1, k):
            a_, b_, w_, h_, area_ = st[q]
            if max(w_, h_) >= long and area_ <= 2.6 * max(w_, h_) and 14 < a_ < w + 14 and 14 < b_ < h + 14:
                e = np.argwhere(l == q)[area_ // 2]
                out.append((int(e[1]) + s[1].start, int(e[0]) + s[0].start - Y))
    return out


if __name__ == '__main__':
    which = sys.argv[1]
    for what in sys.argv[2:]:
        got = {'one-two': one_two, 'lights': lights, 'specks': specks, 'grid': grid_count, 'nearer': nearer, 'added': added, 'hairs': hairs, 'hairs-again': lambda w: hairs(w, 6, True), 'control': control}[what](which)
        if got:
            (OUT / f'both-{what}.json').write_text(json.dumps(got, default=float))
