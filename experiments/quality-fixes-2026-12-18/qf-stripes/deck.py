"""Pass line 5: the pages for the blind reader, and the key.   python deck.py make <seed> | python deck.py read <answers.json>
A pair is one place of a chosen picture as it is and the same with only the grid taken off (`without`, inside the call's cells and 12 px round them)."""
from common import *
PAGES, KEY = O / 'out/deck', O / 'out/deck-key.json'
SIZES = {'three': 128, 'full': 384, 'half': 768, 'phone': 1984}         # px of the picture that a tile shows
WIDE = 6698


def tile(codes, size):
    """What a screen shows of it, in 8 bits."""
    a = np.float32(codes) / 257
    if size == 'three':
        a = cv2.resize(a, None, fx=3, fy=3, interpolation=cv2.INTER_LINEAR)
    elif size != 'full':
        n = a.shape[0] // 2 if size == 'half' else round(a.shape[0] * 1290 / WIDE)
        a = cv2.resize(a, (n, n), interpolation=cv2.INTER_AREA)
    return np.uint8(np.clip(a + .5, 0, 255))


def cut(a, x, y, n):
    h, w = a.shape[:2]
    x0, y0 = int(np.clip(x - n // 2, 0, w - n)), int(np.clip(y - n // 2, 0, h - n))
    return np.array(a[y0:y0 + n, x0:x0 + n], np.float32), x0, y0


def off(v, x0, y0, m):
    """The same codes with the grid off, inside the mask alone."""
    r = (np.maximum(v, 0) / 65535) ** 1.1                       # the root of light, where the call looks
    w = T.without(r)
    return np.where(m[y0:y0 + len(v), x0:x0 + v.shape[1], None] > 0, np.clip(w, 0, 1) ** (1 / 1.1) * 65535, v)


if __name__ == '__main__' and sys.argv[1] == 'make':
    rng = np.random.default_rng(int(sys.argv[2]))
    got = json.loads((O / 'out/survey.json').read_text())
    PAGES.mkdir(parents=True)
    todo = {s: [] for s in SIZES}
    for name, many in (('scarab chosen', 16), ('beetle chosen', 6)):
        read = light(FINISHED[name][0])
        places, cells = got[name]['places'], got[name]['cells']
        m = T.Stripes(cells=cells, count=len(cells), size=read.size).mask(grow=12)
        small = m[::8, ::8] > 0
        free = []
        while len(free) < 8:                                    # for the twins and the plants: lit, smooth, no grid near
            x, y = int(rng.integers(100, read.size[0] - 100)), int(rng.integers(100, read.size[1] - 100))
            v = read.root(read.cut(x - 32, y - 32, 64, 64)).max(2)
            if v[20:44, 20:44].min() > .15 and float(np.sqrt((T._step(v, 1)[20:44, 20:44] ** 2).mean())) < .03 * v.mean() and not small[max(y // 8 - 8, 0):y // 8 + 8, max(x // 8 - 8, 0):x // 8 + 8].any():
                free.append((x, y))
        for size, n in SIZES.items():
            for i in rng.permutation(len(places))[:many]:
                p = places[i]
                v, x0, y0 = cut(read.a, p['x'], p['y'], n)
                todo[size].append(('real', name, p['x'], p['y'], p['strength'], tile(v, size), tile(off(v, x0, y0, m), size)))
            if name == 'scarab chosen':
                for k, kind in enumerate(('twins', 'twins', 'plant', 'plant')):
                    x, y = free[(k + 4 * (size in ('half', 'phone'))) % 8]
                    v, x0, y0 = cut(read.a, x, y, n)
                    u = off(v, x0, y0, m)
                    if kind == 'plant':
                        w = (np.maximum(u, 0) / 65535) ** 1.1
                        c = np.s_[y - y0 - 12:y - y0 + 12, x - x0 - 12:x - x0 + 12]
                        w[c] *= (1 + .15 * T._turned(k % 2, w.shape[:2])[c])[..., None]
                        todo[size].append((kind, name, x, y, 15., tile(np.clip(w, 0, 1) ** (1 / 1.1) * 65535, size), tile(u, size)))
                    else:
                        todo[size].append((kind, name, x, y, 0., tile(u, size), tile(u, size)))
    key, page = {}, 0
    for size, rows in todo.items():
        for lo in range(0, len(rows), 4) if (order := [rows[i] for i in rng.permutation(len(rows))]) else ():
            page += 1
            tiles = []
            for k, (kind, name, x, y, st, with_, without) in enumerate(order[lo:lo + 4]):
                n, a = len(key) + 1, bool(rng.integers(2))
                key[str(n)] = {'size': size, 'kind': kind, 'picture': name, 'x': x, 'y': y, 'strength': st, 'grid': 'A' if a else 'B'}
                two = [np.pad(q, ((26, 8), (4, 4), (0, 0)), constant_values=40) for q in ((with_, without) if a else (without, with_))]
                for q, l in zip(two, 'AB'):
                    cv2.putText(q, f'{n}{l}', (8, 19), cv2.FONT_HERSHEY_SIMPLEX, .55, (255, 255, 255), 1, cv2.LINE_AA)
                tiles.append(np.hstack(two))
            for q, i in zip('ab', range(0, len(tiles), 2)):       # two pairs a file, so that no viewer makes it smaller
                cv2.imwrite(str(PAGES / f'page-{page:02d}{q}.png'), np.vstack(tiles[i:i + 2])[..., ::-1])
    KEY.write_text(json.dumps(key))
    print(len(key), 'pairs on', len(list(PAGES.iterdir())), 'files', {s: len(v) for s, v in todo.items()}, 'largest', max(cv2.imread(str(f)).shape for f in PAGES.iterdir()))
if __name__ == '__main__' and sys.argv[1] == 'read':
    key, said = json.loads(KEY.read_text()), json.loads(pathlib.Path(sys.argv[2]).read_text())
    for size in SIZES:
        row = {n: k for n, k in key.items() if k['size'] == size}
        right = lambda want, pic=None: [said[n]['grid'] == k['grid'] for n, k in row.items() if k['kind'] == want and (pic is None or k['picture'] == pic)]
        a, b, p = right('real', 'scarab chosen'), right('real', 'beetle chosen'), right('plant')
        sure = [said[n]['grid'] == k['grid'] for n, k in row.items() if k['kind'] == 'real' and said[n]['sure']]
        print(f'{size:6} scarab {sum(a)} of {len(a)}: {"SEEN" if sum(a) >= 12 else "not shown to be seen"} | beetle {sum(b)} of {len(b)} | plants {sum(p)} of {len(p)}',
              f'| sure {len(sure)}, right {sum(sure)} | twins called sure', sum(said[n]['sure'] for n, k in row.items() if k['kind'] == 'twins'), 'of 2')
