"""The green scarab's final laid again without seven of its 68 discs, from the kept files, with no fold:

    python -B scarab-discs.py merge      the merge without the grid once more, less two of its 31 specks: into the lane's scratch
    python -B scarab-discs.py lay        first with all 68 discs, which must give both-3 back; then without the seven: finished-both-4.npy
    python -B scarab-discs.py look       lines 1 and 2: where the two files differ, the neighbours' cores, black ground, dimmed lights
    python -B scarab-discs.py deck DECK KEYS | count DECK KEYS ANSWERS.json      line 3: the blind deck, its key outside, and the count by the line
    python -B scarab-discs.py files | sheet      the folder both-4: the TIFF, the two JPGs, what they are made of; and the sheet of the seven places

With `both-5` before the word it is the file without six of them: the disc at 2946, 3010 stays, for the blind read called the file without it farther there. `look` then holds it against both-4 too."""
import json, pathlib, shutil, sys                                               # noqa: E401
HERE = pathlib.Path(__file__).resolve().parent
sys.dont_write_bytecode = True
S = pathlib.Path('G:/strehl-work/qf-mends2/scarab')
OUT_ = [(3792, 2660), (3183, 2134), (4261, 4881), (3919, 5506), (4068, 5270), (3943, 5329), (2946, 3010)]
TO = sys.argv.pop(1) if sys.argv[1:2] == ['both-5'] else 'both-4'
KEPT = (2946, 3010)                                                             # the one of the seven that stays in both-5
OUT_ = [q for q in OUT_ if TO == 'both-4' or q != KEPT]
NOGRID = S / ('nogrid' if TO == 'both-4' else 'nogrid-5')
STAY = [(3909, 5512, 4), (3926, 5507, 3), (4063, 5279, 6), (4073, 5272, 4)]     # the neighbours whose cores must not move
FADE = 4


def merge():
    """The one-exposure merge laid over the newer merge by the mask of qf-stripes. With all its specks it must be the kept merge, bit for bit."""
    sys.path.insert(0, str(HERE.parent / 'qf-stripes'))
    import candidate as c
    np, ph = c.np, sys.modules['bench.photograph']
    kept = pathlib.Path('G:/strehl-work/finals-2026-12-27/green-scarab-CANDIDATE-no-grid/merge')
    cells, all_ = json.loads(c.PLACES.read_text()), list(c.SPECKS)
    full = c.area(cells)
    print('the mask made again is the kept one:', bool((np.uint8(full * 255 + .5) == np.load(kept / 'mask.npy', mmap_mode='r')).all()) if np.load(kept / 'mask.npy', mmap_mode='r').shape == full.shape
          else np.load(kept / 'mask.npy', mmap_mode='r').shape, np.load(kept / 'mask.npy', mmap_mode='r').dtype, flush=True)
    c.SPECKS[:] = [q for q in all_ if (q[0] - 44, q[1] + 181) not in OUT_]
    print('specks', len(all_), 'and now', len(c.SPECKS))
    less = c.area(cells)
    (NOGRID / 'merge').mkdir(parents=True, exist_ok=True)
    to = NOGRID / 'merge/master.tiff'
    shutil.copyfile(kept / 'master.tiff', to)
    P, Q, K = (np.rot90(ph.opened(f), 1) for f in (c.MERGES['scarab merge, newer'], c.MERGES['scarab one exposure'], kept / 'master.tiff'))
    import tifffile
    new = np.rot90(tifffile.memmap(to, mode='r+'), 1)
    mix = lambda m, s: np.where(m[s][..., None] > 0, P[s] + m[s][..., None] * (np.asarray(Q[s], np.float32) - P[s]), P[s]).astype(np.float32)
    for x, y in [q for q in OUT_ if q in ((3943, 5329), KEPT)]:
        s = np.s_[y - 14:y + 15, x - 14:x + 15]
        a, k = mix(full, s), np.asarray(K[s])
        moved = full[s] != less[s]
        print(x, y, 'the kept merge made again: px off', int((a != k).any(-1).sum()), 'by at most', float(np.abs(a - k).max()), '| px that the speck held', int(moved.sum()), '| their reach', round(float(np.hypot(*(np.argwhere(moved) - 14).T).max()), 1))
        new[s][moved] = mix(less, s)[moved]
    new.base.flush() if hasattr(new.base, 'flush') else None
    del new
    b = np.rot90(tifffile.memmap(to, mode='r'), 1)
    print('px of the merge that changed', sum(int((np.asarray(b[i:i + 512]) != K[i:i + 512]).any(-1).sum()) for i in range(0, len(b), 512)))


def lay():
    sys.path.insert(0, str(HERE.parent / 'qf-mends'))
    import both
    import choose
    np, Y, OUT = both.np, both.Y, both.OUT
    old, three = (np.load(OUT / f'finished-{n}.npy', mmap_mode='r') for n in ('newer', 'both-3'))
    t = both.newer()

    def before(which):
        parts = list(both.cells_of_it())
        for name in both.WINDOWS:
            z = np.load(OUT / f'light-{name}.npz')
            m = z['laid']
            if which == 'without':
                m = both.state(name)[1]
                print(name, 'px of the mask that the taking out moves', int((m != z['laid']).sum()), flush=True)
            elif not np.array_equal(both.state(name)[1], m):
                sys.exit(f'{name}: the mask is not made again')
            parts.append((int(z['at'][1]), int(z['at'][0]), z['light'], m))
        codes, _ = t.run(parts)
        return np.array(codes)

    def disc(new, x, y, r, hard=False):
        """The newer final's light laid back in the finished picture, as again.py does it, or with the hard rim of disc.py."""
        n = r + (1 if hard else FADE)
        c = np.s_[y + Y - n:y + Y + n + 1, x - n:x + n + 1]
        i, j = np.ogrid[c]
        d = np.hypot(i - y - Y, j - x)
        w = np.clip(r - d if hard else (r + FADE - d) / FADE, 0, 1)[..., None]
        w = w if hard else w * w * (3 - 2 * w)
        new[c] = np.where(w > 0, np.rint(old[c] * w + new[c] * (1 - w)), new[c]).astype(np.uint16)

    def after(new, stay):
        if stay(choose.LAST):
            disc(new, *choose.LAST, hard=True)
        for q in choose.AGAIN + choose.TOOTH:
            if stay(q):
                disc(new, *q[:3])
        return new

    proof = after(before('all'), lambda q: True)
    off = sum(int((proof[i:i + 512] != three[i:i + 512]).any(-1).sum()) for i in range(0, len(proof), 512))
    print('laid again with all 68 discs: px that differ from both-3:', off, flush=True)
    del proof
    if off:
        sys.exit('the way does not give both-3 back: nothing is made')
    gone = lambda q: tuple(q[:2]) in OUT_
    n = sum(map(len, choose.HOLD.values()))
    for v in choose.HOLD.values():
        v[:] = [q for q in v if not gone(q)]
    both.NOGRID = NOGRID
    print('discs out of the mask of the mends', n - sum(map(len, choose.HOLD.values())), '; out of the finished picture', sum(gone(q) for q in [choose.LAST] + choose.AGAIN + choose.TOOTH), flush=True)
    new = after(before('without'), lambda q: not gone(q))
    np.save(OUT / f'finished-{TO}.npy', new)
    print('made', new.shape, new.dtype)


RIM = {(3792, 2660): 7 + 1 + 48, (3183, 2134): 4 + 1 + 48, (3943, 5329): 4 + 2 + 48, (2946, 3010): 3 + 2 + 48, (4261, 4881): 5, (3919, 5506): 4 + 4, (4068, 5270): 3 + 4}      # the disc, its soft edge, the reach of the last row
REVIEW = pathlib.Path('G:/strehl-work/qf-review-mends2/out/s')                  # the reviewer's shots through the whole finish, 69 px round each disc, sound within 26 px of its middle


def shots():
    d = json.loads((REVIEW / 'discs2.json').read_text())
    return {(p['x'], p['y']): REVIEW / f'top-{q}.npy' for q, p in enumerate(d) if (REVIEW / f'top-{q}.npy').exists()}


def look():
    import mends as m
    np = m.np
    A, B = (np.load(f'G:/strehl-work/qf-mends/out/finished-{n}.npy', mmap_mode='r') for n in ('both-3', TO))
    moved, lit, dark = np.zeros(A.shape[:2], bool), 0, 0
    for i in range(0, len(A), 512):
        a, b = np.asarray(A[i:i + 512]), np.asarray(B[i:i + 512])
        moved[i:i + 512] = (a != b).any(-1)
        lit, dark = lit + int(((a.max(-1) == 0) & (b.max(-1) > 0)).sum()), dark + int(((a.max(-1) > 0) & (b.max(-1) == 0)).sum())
    i, j = np.nonzero(moved)
    i += 181                                                                    # rows of the merge
    d = np.array([np.hypot(j - x, i - y) for x, y in OUT_])
    out = (d > np.array([RIM[q] for q in OUT_])[:, None]).all(0)
    print('shape', A.shape, B.shape, A.dtype, B.dtype, '| px that differ', len(i), '| beyond the reach of every disc', int(out.sum()), '| ground lit', lit, 'newly black', dark)
    who = d.argmin(0)
    size = np.abs(np.asarray(A[i - 181, j], np.int32) - B[i - 181, j]).max(-1) / 257
    for q, p in enumerate(OUT_):
        v = who == q
        print(p, 'reach', RIM[p], 'px that differ', int(v.sum()), 'farthest', round(float(d[q][v].max()), 1), 'most', round(float(size[v].max()), 1), 'of 255; by over one step', int((size[v] > 1).sum()), ', of them farthest', round(float(d[q][v & (size > 1)].max()), 1))
    if TO == 'both-5':                                                          # as both-4 beyond the reach of the disc that stays, as both-3 within it
        C, (x, y) = np.load('G:/strehl-work/qf-mends/out/finished-both-4.npy', mmap_mode='r'), KEPT
        off = [0, 0, 0, 0]
        for i0 in range(0, len(A), 512):
            a, b, c = (np.asarray(v[i0:i0 + 512]) for v in (A, B, C))
            near = np.hypot(np.arange(i0, i0 + len(a))[:, None] + 181 - y, np.arange(a.shape[1])[None] - x) <= RIM[KEPT]
            off = [off[0] + int(((b != c).any(-1) & ~near).sum()), off[1] + int((~near).sum()), off[2] + int(((b != a).any(-1) & near).sum()), off[3] + int(near.sum())]
        print(f'reach of the disc that stays: {RIM[KEPT]} px. Outside it {off[0]} of {off[1]} px differ from both-4; inside it {off[2]} of {off[3]} differ from both-3')
    for x, y, r in STAY:
        c = np.s_[y - 181 - r:y - 181 + r + 1, x - r:x + r + 1]
        core = np.hypot(*np.mgrid[-r:r + 1, -r:r + 1]) <= r
        e = np.abs(np.asarray(A[c], np.int32) - B[c]).max(-1) * core / 257
        print('neighbour', x, y, r, ': px of its core', int(core.sum()), 'that differ', int((e > 0).sum()), 'by at most', round(float(e.max()), 2), '; at', [(x + int(b) - r, y + int(a) - r, round(float(e[a, b]), 2)) for a, b in np.argwhere(e > 0)][:12])
    named, tops, sh = [], [0, 0], shots()
    for x, y in OUT_:
        n = 62
        c = np.s_[y - 181 - n:y - 181 + n + 1, x - n:x + n + 1]
        a, b = (np.asarray(v[c], np.float32) / 257 for v in (A, B))
        s, on = np.full(a.shape, np.nan, np.float32), np.zeros(a.shape[:2], bool)
        s[n - 34:n + 35, n - 34:n + 35] = np.asarray(np.load(sh[x, y]), np.float32)
        on[n - 24:n + 25, n - 24:n + 25] = True
        full = np.where(np.isnan(s), a, s)
        hs = [m.height(np.ascontiguousarray(full[..., k])) for k in range(3)]
        ring = m.search(a, b)
        tops[0] += len(ring)
        for v in ring:
            true = float(hs[v[2]][v[0], v[1]])
            if not on[v[0], v[1]] or true >= .8 * v[3]:
                named.append((x - n + v[1], y - n + v[0], v[2], 'ring', round(v[3], 1), round(v[4], 1), round(true, 1) if on[v[0], v[1]] else None))
        inf = np.where(np.isnan(s), 255, s)
        own = m.darkened(a, b, inf.astype(np.float32))
        tops[1] += len(own)
        named += [(x - n + v[1], y - n + v[0], v[2], 'C', *(round(z, 1) for z in v[3:5]), round(v[5], 1) if on[v[0], v[1]] else None) for v in own]
    named = sorted(set(named))
    print('lights whose height falls by over a fifth', tops[0], '; named by the ring', sum(v[3] == 'ring' for v in named), '; named by C', sum(v[3] == 'C' for v in named))
    for v in named:
        print('  ', v)
    (S / ('named.json' if TO == 'both-4' else 'named-5.json')).write_text(json.dumps(named))


def deck(to, keys):
    import base64, importlib.util, secrets, zlib                                # noqa: E401
    two = importlib.util.spec_from_file_location('second', HERE / 'second-deck.py')
    second = importlib.util.module_from_spec(two)
    two.loader.exec_module(second)
    np, cv2, h = second.np, second.cv2, second.HALF
    files = {n: np.load(f'G:/strehl-work/qf-mends/out/finished-{n}.npy', mmap_mode='r') for n in ('both-3', 'both-4')}
    sh, to, keys = shots(), pathlib.Path(to), pathlib.Path(keys)
    lot = np.random.default_rng(secrets.randbits(128))
    at = lambda v, x, y: np.float32(v[y - 181 - h:y - 181 + h + 1, x - h:x + h + 1]) / 257

    def shot(x, y):
        """Out of the square of the disc that lies nearest."""
        a, b = min(sh, key=lambda q: np.hypot(q[0] - x, q[1] - y))
        i, j = 34 + y - b, 34 + x - a
        if max(abs(y - b), abs(x - a)) + h > 26:
            sys.exit(f'no shot is kept at {x}, {y}')
        return np.float32(np.load(sh[a, b])[i - h:i + h + 1, j - h:j + h + 1])
    places = [('seven', x, y) for x, y in OUT_]
    places += [('named', x, y) for x, y in dict.fromkeys((v[0], v[1]) for v in json.loads((S / 'named.json').read_text())) if (x, y) not in OUT_]
    places += [('neighbour', x, y) for x, y, _ in STAY[2:]]                     # the two whose cores moved
    cards = [{'kind': k, 'x': x, 'y': y, 'left': files_[0]} for k, x, y in places for files_ in [lot.permutation(['both-3', 'both-4']).tolist()]]
    seven = cards[:7]
    cards += [dict(seven[int(q)], kind='same', file=['both-3', 'both-4'][int(lot.integers(2))]) for q in lot.permutation(7)[:4]]
    cards += [dict(seven[int(q)], kind='again', left={'both-3': 'both-4', 'both-4': 'both-3'}[seven[int(q)]['left']]) for q in lot.permutation(7)[:6]]
    whole = []
    for (x, y) in [q for q in sh if min(np.hypot(q[0] - a, q[1] - b) for a, b in OUT_) > 60]:                 # a light that stands in the shot and in the file, to be wiped out on one side
        g, v = np.float32(np.load(sh[x, y])), np.float32(files['both-4'][y - 181 - 34:y - 181 + 35, x - 34:x + 35]) / 257
        a, b = (cv2.dilate(p, np.ones((3, 3), np.uint8)) - (cv2.blur(p, (11, 11)) * 121 - cv2.blur(p, (5, 5)) * 25) / 96 for p in (g, v))
        low = np.minimum(a, b)[25:44, 25:44].max(-1)
        i, j = np.unravel_index(int(low.argmax()), low.shape)
        if low[i, j] >= 30 and all(np.hypot(x + j - 9 - p, y + i - 9 - q) > 30 for p, q in whole):
            whole.append((int(x + j - 9), int(y + i - 9)))
    cards += [{'kind': 'wiped', 'x': x, 'y': y, 'left': ('whole', 'wiped')[int(lot.integers(2))]} for x, y in (whole[int(q)] for q in lot.permutation(len(whole))[:6])]
    if sum(c['kind'] == 'wiped' for c in cards) != 6:
        sys.exit('too few lights for the checks')
    cards = [cards[int(q)] for q in lot.permutation(len(cards))]
    to.mkdir(parents=True), keys.mkdir(parents=True)
    for n, c in enumerate(cards, 1):
        sides = {k: at(v, c['x'], c['y']) for k, v in files.items()}
        if c['kind'] == 'same':
            sides = dict.fromkeys(sides, sides[c['file']])
        if c['kind'] == 'wiped':
            v = sides['both-4'].copy()
            rim = np.concatenate([v[h - 5, h - 5:h + 6], v[h + 5, h - 5:h + 6], v[h - 5:h + 6, h - 5], v[h - 5:h + 6, h + 5]])
            v[h - 4:h + 5, h - 4:h + 5] = np.median(rim, 0)
            sides = {'whole': sides['both-4'], 'wiped': v}
        right = next(v for k, v in sides.items() if k != c['left'])
        cv2.imwrite(str(to / f'card-{n:02d}.png'), second.card(n, (shot(c['x'], c['y']), sides[c['left']], right))[..., ::-1])
    key = {'cards': cards, 'pictures': [second.sha(to / f'card-{n:02d}.png') for n in range(1, len(cards) + 1)]}
    (keys / 'key.sealed').write_bytes(base64.b85encode(zlib.compress(json.dumps(key).encode(), 9)))
    (to / 'READ-ME.txt').write_text(f"""{len(cards)} cards. On each the sharp shot stands on the left, and two sides beside it. The lower row is the same, 2 stops brighter.
The marks at the frame point at the place in the middle. Which side is nearer to the sharp shot there, in form, light and colour: the middle and what lies right round it?
Answer each card with left, right or alike, and say in words what you see. A difference that you see, however slight, is a side. Alike is where you see none or cannot say.
Some cards are checks. Look at the pictures by eye, and at every one of them. Write the answers to a file: {{"1": "left: the point is whole", "2": "alike", ...}}.
""", 'utf-8')
    from collections import Counter
    print(len(cards), 'cards', dict(Counter(c['kind'] for c in cards)), '| lights that could be wiped', len(whole), '| the key', second.sha(keys / 'key.sealed'))


def count(to, keys, answers):
    import base64, hashlib, zlib                                                # noqa: E401
    key = json.loads(zlib.decompress(base64.b85decode((pathlib.Path(keys) / 'key.sealed').read_bytes())))
    said, cards = {int(n): v.split(':')[0].strip().lower() for n, v in json.loads(pathlib.Path(answers).read_text('utf-8')).items()}, key['cards']
    if sorted(said) != list(range(1, len(cards) + 1)) or not set(said.values()) <= {'left', 'right', 'alike'}:
        sys.exit('every card wants left, right or alike')
    if [hashlib.sha256((pathlib.Path(to) / f'card-{n:02d}.png').read_bytes()).hexdigest() for n in range(1, len(cards) + 1)] != key['pictures']:
        sys.exit('a card is not as it was made')
    other = {'both-3': 'both-4', 'both-4': 'both-3', 'whole': 'wiped', 'wiped': 'whole'}
    near = [None if said[n] == 'alike' else c['left'] if said[n] == 'left' else other[c['left']] for n, c in enumerate(cards, 1)]
    of = lambda kind: [(c['x'], c['y'], v) for c, v in zip(cards, near) if c['kind'] == kind]
    first = {(x, y): v for x, y, v in of('seven')}
    slips = {'same': sum(v is not None for *_, v in of('same')), 'wiped': sum(v != 'whole' for *_, v in of('wiped')), 'again': sum({v, first[x, y]} == {'both-3', 'both-4'} for x, y, v in of('again'))}
    if max(slips.values()) > 1:
        print(json.dumps({'slips': slips, 'counted': 'no: too many slips'}))
        return
    word = {'both-4': 'nearer', None: 'alike', 'both-3': 'FARTHER'}
    n = [sum(v == k for v in first.values()) for k in ('both-4', None, 'both-3')]
    print(json.dumps({'slips': slips, 'both-4 at the seven: nearer, alike, farther': n, 'the line': 'PASSED' if n[2] == 0 and n[0] >= 5 else 'FAILED', 'the seven': [[x, y, word[v]] for (x, y), v in first.items()],
                      'what is placed, by the rule written before the read': 'neither' if n[2] or n[0] < 5 else 'both-5: the disc at 4068, 5270 goes back in' if any(v == 'both-3' for *_, v in of('named') + of('neighbour')) else 'both-4',
                      'named lights': [[x, y, word[v]] for x, y, v in of('named')], 'the two neighbours': [[x, y, word[v]] for x, y, v in of('neighbour')]}))


def files():
    """As again.py made both-3: the finish's own writer, over the newer final's file for what lies beyond the photograph."""
    sys.path.insert(0, str(HERE.parent / 'qf-mends'))
    import both_pack as P
    gone = lambda q: tuple(q[:2]) in OUT_
    from choose import AGAIN, TOOTH
    last, own, G = P.LAST, P.file, P.G
    for v in P.HOLD.values():
        v[:] = [q for q in v if not gone(q)]
    P.SPECKS[:] = [q for q in P.SPECKS if (q[0] - 44, q[1] + 181) not in OUT_]
    P.TO, P.file = G / TO, lambda q: own(TO if q == 'both' else q)
    P.made()
    f = P.TO / f'{P.NAME}.tif.made.json'
    r = json.loads(f.read_text('utf-8'))
    r['made of'] |= {'the final before it, with all 68 discs': P.sha(G / 'both-3' / f'{P.NAME}.tif'), f'the merge without the grid, less {2 if TO == "both-4" else 1} of its specks': P.sha(NOGRID / 'merge/master.tiff')}
    two = r['change two, the mends']
    two['held back last, in the finished picture'], two['the ten discs'] = None, [q for q in two['the ten discs'] if tuple(q[:2]) != tuple(last[:2])]
    r['laid back into the finished picture'] = {'what': 'the light of the final before the two changes, full up to the radius and nothing of it 4 px farther', 'discs, x, y, px, what': [q for q in AGAIN + TOOTH if not gone(q)]}
    if TO == 'both-5':
        r['a disc that stays, for a blind reader found the picture without it farther from the shot: x, y'] = KEPT
    r['taken out, for a review found them farther from the sharp shot than what they replaced: x, y'] = OUT_
    r['scripts'] = r['scripts'].split(':')[0].replace('/qf-mends at', '/qf-mends2/scarab-discs.py at') + ': merge, lay, files'
    f.write_text(json.dumps(r, indent=1), 'utf-8')
    a, b = (P.tifffile.imread(G / n / f'{P.NAME}.tif') for n in (TO, 'both-3'))
    print('form as both-3', P.form(P.TO / f'{P.NAME}.tif') == P.form(G / 'both-3' / f'{P.NAME}.tif'), '| px of the two files that differ', int((a != b).any(-1).sum()))
    final = pathlib.Path('G:/strehl-work/finals-2026-12-28/green-scarab-a2-no-grid-mended.tif')
    print('both-3 is the placed final, byte for byte', P.sha(final) == P.sha(G / 'both-3' / f'{P.NAME}.tif'))


SEEN = [(3792, 2660, 'A small green light is whole again. Its right half was grey.'), (3183, 2134, 'A small green point is a little brighter. The weakest change of all.'),
        (4261, 4881, 'A yellow blob beside a small light is gone.'), (3919, 5506, 'Yellow between two small lights is gone.'), (4068, 5270, 'A yellow blob on dark red is gone.'),
        (3943, 5329, 'A yellow blob at the rim of a green light is gone.'), (2946, 3010, 'A pale spot is gone.')]


def sheet():
    sys.path.insert(0, str(HERE.parent / 'qf-mends'))
    import show
    np, cv2, text = show.np, show.cv2, show.text
    A, B = (np.load(f'G:/strehl-work/qf-mends/out/finished-{n}.npy', mmap_mode='r') for n in ('both-3', TO))
    side, gap, rows, some = 200, 12, [], [q for q in SEEN if q[:2] in OUT_]
    number = {7: 'seven', 6: 'six'}[len(some)]
    wide = 2 * side * 3 + gap
    for k, (x, y, words) in enumerate(some, 1):
        row = np.full((side * 3 + 84, wide, 3), 18, np.uint8)
        text(row, f'{k}. {words}', 4, 28, .72, (235, 235, 235))
        for n, (what, a) in enumerate((('The final of 28 December', A), (f'Without the {number} discs', B))):
            at = n * (side * 3 + gap)
            text(row, what, at + 4, 60, .66, (120, 200, 255))
            c = np.s_[y - 181 - side // 2:y - 181 + side // 2, x - side // 2:x + side // 2]
            row[78:78 + side * 3, at:at + side * 3] = (np.asarray(a[c]) // 257).astype(np.uint8)[..., ::-1].repeat(3, 0).repeat(3, 1)
            mid = at + side * 3 // 2, 78 + side * 3 // 2                        # short marks at the frame that point at the place
            for p, q in (((mid[0], 78), (mid[0], 100)), ((mid[0], 77 + side * 3), (mid[0], 55 + side * 3)), ((at, mid[1]), (at + 22, mid[1])), ((at + side * 3 - 1, mid[1]), (at + side * 3 - 23, mid[1]))):
                cv2.line(row, p, q, (255, 255, 255), 2)
        rows.append(row)
    head, low = np.full((50, wide, 3), 18, np.uint8), np.full((96, wide, 3), 18, np.uint8)
    text(head, f'Green scarab: {number} small places put right. 3 times enlarged.', 4, 34, .8, (235, 235, 235))
    for n, words in enumerate(('The white marks at the frame point at the place. Each is 10 to 20 px wide.', 'On a whole screen nothing is seen of it. Everything else in the picture is unchanged to the eye.', 'For this photograph only.')):
        text(low, words, 4, 24 + 26 * n, .58, (200, 200, 200))
    out = pathlib.Path(f'G:/strehl-work/qf-mends/{TO}/for-the-owner.png')
    im = np.vstack([head, *rows, low])
    out.write_bytes(cv2.imencode('.png', im)[1])
    print(out, im.shape)


if __name__ == '__main__':
    {'merge': merge, 'lay': lay, 'look': look, 'deck': deck, 'count': count, 'files': files, 'sheet': sheet}[sys.argv[1]](*sys.argv[2:])
