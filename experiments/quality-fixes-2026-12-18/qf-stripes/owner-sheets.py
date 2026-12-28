"""The owner's sheets: chosen, newer and one sharp shot, one framing, 3:1 above and 1:1 below.   python owner-sheets.py [three]
A shot has no finish: its light is brought to the finished colours by a fit on the same place, so its colours are near and its softness is its own."""
from candidate import *
import shots as SH
OUT = O / 'for-the-owner'
SIDE, GAP = 438, 8


def text(p, words, x, y, size=.55):
    cv2.putText(p, words, (x, y), cv2.FONT_HERSHEY_SIMPLEX, size, (232, 226, 214), 1, cv2.LINE_AA)


def cut(read, x, y, n):
    a = np.float32(read.cut(x - n // 2, y - n // 2, n, n)) / 257
    return a


def of_shot(windows, merge, read, x, y, move):
    """438 x 438 px of the shot that is sharp there, in the finished colours; None outside the windows."""
    X, Y = x - move[0], y - move[1]
    for s in windows:
        if not s.holds(X, Y, SIDE // 2 + 4):
            continue
        k = s.sharp([(X, Y)])[0]
        if k is None:
            continue
        a, b = X - SIDE // 2, Y - SIDE // 2
        root = lambda v: np.sqrt(np.maximum(v, 0))
        blur = lambda v: cv2.GaussianBlur(np.float32(v), (0, 0), 3)
        m, f = root(merge.cut(a, b, SIDE, SIDE)), cut(read, x, y, SIDE)
        full = lambda v: np.concatenate([v.reshape(-1, 3), np.ones((v.size // 3, 1), np.float32)], 1)
        fit = np.linalg.lstsq(full(blur(m)[::3, ::3]), blur(f)[::3, ::3].reshape(-1, 3), rcond=None)[0]     # the colours, then a curve that only climbs
        q = np.linspace(0, 1, 101)
        here, out = full(m) @ fit, full(root(s.cut(int(k), a, b, SIDE, SIDE))) @ fit
        for c in range(3):
            out[:, c] = np.interp(out[:, c], np.maximum.accumulate(np.quantile(here[:, c], q) + 1e-4 * q), np.quantile(f[..., c], q))
        return np.clip(out.reshape(SIDE, SIDE, 3), 0, 255)
    return None


def sheet(name, title, tiles):
    tiles = [(l if a is not None else 'no sharp shot is kept here', a) for l, a in tiles]
    n = len(tiles)
    p = np.full((44 + 2 * (SIDE + GAP + 24), n * (SIDE + GAP) + GAP, 3), 22, np.uint8)
    text(p, title, GAP, 28, .62)
    for i, (label, a) in enumerate(tiles):
        x = GAP + i * (SIDE + GAP)
        if a is None:
            text(p, label, x, 60, .5)
            continue
        c = SIDE // 2 - SIDE // 6
        near = cv2.resize(a[c:c + SIDE // 3, c:c + SIDE // 3], (SIDE, SIDE), interpolation=cv2.INTER_NEAREST)
        for j, (v, how) in enumerate(((near, 'three times as large'), (a, 'full size'))):
            y = 44 + j * (SIDE + GAP + 24)
            text(p, f'{label}, {how}', x, y + 16, .5)
            p[y + 24:y + 24 + SIDE, x:x + SIDE] = np.uint8(np.clip(v + .5, 0, 255))
    OUT.mkdir(exist_ok=True)
    cv2.imwrite(str(OUT / f'{name}.png'), p[..., ::-1])
    print(name, p.shape, flush=True)


def three(places=((2988, 2844), (1780, 2428), (2132, 5300))):
    """The three places of the newer picture that are strongest by the call and that the candidate mends, three times as large."""
    W = [SH.Shots(f'scarab-{k}') for k in (1, 2, 3)]
    newer, cured, base = light(FINISHED['scarab newer'][0]), light(TIF), light(MERGES['scarab merge, newer'])
    c, step = SIDE // 2 - SIDE // 6, SIDE + GAP
    foot = ('Seen: at three times. At full size: in your chosen picture only the worst dozen, if you look there; the newer picture was not tried at full size.',
            'Not seen: at half size, so not on a phone either, unless you zoom in. In print: not under about 57 x 77 cm (reckoned, not tried).',
            'Three places about as strong were left as they are: 3732,1572; 4764,3068; 3132,2676.')
    p = np.full((40 + 3 * (SIDE + 30) + 78, 3 * step + GAP, 3), 22, np.uint8)
    text(p, 'The green scarab: three of the worst places that were mended, three times as large', GAP, 26, .62)
    for j, (x, y) in enumerate(places):
        top = 40 + j * (SIDE + 30)
        for i, (label, a) in enumerate((('newer picture', cut(newer, x, y, SIDE)), ('candidate', cut(cured, x, y, SIDE)), ('one sharp shot', of_shot(W, base, newer, x, y, (44, -181))))):
            text(p, label if a is not None else 'no sharp shot is kept here', GAP + i * step, top + 17, .5)
            if a is not None:
                near = cv2.resize(a[c:c + SIDE // 3, c:c + SIDE // 3], (SIDE, SIDE), interpolation=cv2.INTER_NEAREST)
                p[top + 24:top + 24 + SIDE, GAP + i * step:GAP + i * step + SIDE] = np.uint8(np.clip(near + .5, 0, 255))
    for k, words in enumerate(foot):
        text(p, words, GAP, len(p) - 56 + 22 * k, .5)
    cv2.imwrite(str(OUT / 'scarab-no-grid-3x-3.png'), p[..., ::-1])
    print(p.shape)


if __name__ == '__main__' and sys.argv[1:] == ['three']:
    three()
elif __name__ == '__main__':
    got = json.loads((O / 'out/survey.json').read_text())
    for animal, chosen, newer, move, windows, merge, say in (
            ('green-scarab', 'scarab chosen', 'scarab newer', (44, -181), ('scarab-1', 'scarab-2', 'scarab-3'), 'scarab merge, newer', 'The green scarab'),
            ('black-jewel-beetle', 'beetle chosen', 'beetle newer', (0, 0), ('beetle',), 'beetle merge, newer', 'The black jewel beetle')):
        W = [SH.Shots(w) for w in windows]
        reads, base = {'your choice': light(FINISHED[chosen][0]), 'newer picture': light(FINISHED[newer][0])}, light(MERGES[merge])
        here = lambda p: any(s.holds(p['x'] - move[0], p['y'] - move[1], SIDE // 2 + 4) for s in W)
        places = [p for p in got[chosen]['places'] if here(p)]
        print(animal, len(places), 'of', len(got[chosen]['places']), 'places have a shot')
        cells = {(c['x'] // 64, c['y'] // 64) for n in (chosen, newer) for c in got[n]['cells']}
        if len(places) < 3:                                     # then the places come first, and the sheet says that no shot is kept there
            places = got[chosen]['places']
        middle = sorted(places, key=lambda p: p['cells'] * p['steps'])
        rest = [p for p in middle if np.hypot(p['x'] - middle[-1]['x'], p['y'] - middle[-1]['y']) > SIDE]
        rng = np.random.default_rng(5)
        read = reads['your choice']
        while True:                                             # bright and busy, and no cell near
            s = W[int(rng.integers(len(W)))]
            q = {'x': int(rng.integers(s.x + 224, s.x + s.wide - 224)) + move[0], 'y': int(rng.integers(s.y + 224, s.y + s.high - 224)) + move[1]}
            if min(q['x'], q['y'], read.size[0] - q['x'], read.size[1] - q['y']) > 240 and cut(read, q['x'], q['y'], 146).max(2).mean() > 90 and not any(
                    (q['x'] // 64 + i, q['y'] // 64 + j) in cells for i in range(-4, 5) for j in range(-4, 5)):
                break
        for which, p, words in (('worst', middle[-1], 'where the grid is at its worst'), ('typical', rest[len(rest) // 2], 'a usual place with the grid'), ('none', q, 'a place without a grid')):
            tiles = [(n, cut(r, p['x'], p['y'], SIDE)) for n, r in reads.items()] + [('one sharp shot', of_shot(W, base, reads['newer picture'], p['x'], p['y'], move))]
            sheet(f'{animal}-{which}', f'{say}: {words}', tiles)
            print('   ', which, p)
        if animal == 'green-scarab' and TIF.is_file():
            cured = light(TIF)
            for i, p in enumerate(({'x': 2988, 'y': 2844}, {'x': 3956, 'y': 5316})):      # changed places that a window covers
                sheet(f'{animal}-cured-{i + 1}', f'{say}: what was left of the grid, and the new candidate',
                      [('newer picture', cut(reads['newer picture'], p['x'], p['y'], SIDE)), ('candidate', cut(cured, p['x'], p['y'], SIDE)), ('one sharp shot', of_shot(W, base, reads['newer picture'], p['x'], p['y'], move))])
                print('    cured', p)
    read = light(FINISHED['second chosen'][0])                  # no grid in it, no newer picture, no kept window
    rng = np.random.default_rng(5)
    while True:
        x, y = int(rng.integers(240, read.size[0] - 240)), int(rng.integers(240, read.size[1] - 240))
        v = cut(read, x, y, 146).max(2)
        if v.mean() > 90 and v.max() > 240:
            break
    sheet('second-beetle-none', 'The second beetle: no grid', [('your choice', cut(read, x, y, SIDE))])
    print('second', x, y)
