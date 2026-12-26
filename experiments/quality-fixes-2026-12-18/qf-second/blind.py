"""The blind look of rule.txt.   python -B blind.py make | tell answers.json"""
from lay import *
A = ME / 'apart'; Z = 3
if sys.argv[1] == 'make':
    rng = np.random.default_rng(77001); J = []; numb = []
    for c in ('harsh', 'crossed'):
        D = json.loads((OUT / f'places-{c}.json').read_text()); S = sharpest(c, sorted({(d['x'], d['y']) for d in D}))
        for d in D:
            a, b = (f"{c}-{v}" for v in d['pair']); x, y = d['x'], d['y']; m = max(int(np.abs(cut(a, x, y, stops=t).astype('i4') - cut(b, x, y, stops=t)).max()) for t in (0, 2)); d['shown'] = m; d['win'], d['s1'], d['s2'] = S[x, y]
            (numb if m <= 3 else J).append(d)
    B = [dict(d, two=list(d['pair'])[::(1 if rng.integers(2) else -1)], check='') for d in J]; i = list(rng.permutation(len(J)))
    pick = lambda k: [i.pop() for _ in range(k)]
    B += [dict(B[q], two=B[q]['two'][::-1], check='again') for q in pick(4)]
    B += [dict(J[q], two=[J[q]['pair'][1]] * 2, check='same') for q in pick(4)]
    B += [dict(J[q], two=[J[q]['pair'][1]] * 2, check=k, side=int(rng.integers(2))) for k in ('blur', 'light') for q in pick(4)]
    for c in ('harsh', 'crossed'):
        T = [b for b in B if b['c'] == c]; w = {(b['x'], b['y'], b['win'], b['s1']) for b in T} | {(b['x'], b['y'], b['win'], b['s2']) for b in T if abs(b['s2'] - b['s1']) > 3}; L = lay(c, f'shots-{c}', w)
        for b in T: b['l1'] = L[b['x'], b['y'], b['win'], b['s1']]; b['l2'] = L.get((b['x'], b['y'], b['win'], b['s2'])) if abs(b['s2'] - b['s1']) > 3 else None
    def tile(b, s, t):
        n = f"{b['c']}-{b['two'][s]}"; x, y = b['x'], b['y']
        if b.get('side') == s and b['check'] == 'blur': return (gb(cut(n, x, y, 55, t).astype('f4'), 2.)[10:-10, 10:-10] + .5).astype('u1')
        v = cut(n, x, y, stops=t)
        if b.get('side') == s and b['check'] == 'light': v = np.clip(v + 40. * np.exp(-((np.arange(90) - b['px'][0]) ** 2 + (np.arange(90)[:, None] - b['px'][1]) ** 2) / 72.)[..., None], 0, 255).astype('u1')
        return v
    for b in B: b['px'] = [int(v) for v in rng.integers(25, 65, 2)]
    o = rng.permutation(len(B)); cells = []; key = []
    for n, q in enumerate(o, 1):
        b = B[q]; b['n'] = n; key.append(b); up = lambda v: np.pad(v.repeat(Z, 0).repeat(Z, 1), ((0, 4), (0, 6), (0, 0)), constant_values=90)
        im = np.vstack([np.hstack([up(v) for v in (cut(b['l1'], b['x'], b['y'], stops=t), tile(b, 0, t), tile(b, 1, t), cut(b['l2'], b['x'], b['y'], stops=t) if b['l2'] else np.full((90, 90, 3), 40, 'u1'))]) for t in (0, 2)])
        hd = np.zeros((24, im.shape[1], 3), 'u1'); [cv2.putText(hd, s, (6 + 276 * j, 17), 0, .55, (255, 255, 0), 1, 16) for j, s in enumerate((f'{n}  shot', 'A', 'B', 'second shot' if b['l2'] else ''))]; cells.append(np.pad(np.vstack([hd, im]), ((0, 10), (0, 0), (0, 0)), constant_values=90))
    for i in range(0, len(cells), 2): cv2.imwrite(str(ME / 'sheets' / f'blind-{i // 2 + 1:02d}.png'), np.vstack(cells[i:i + 2])[..., ::-1])
    (A / 'key.json').write_text(json.dumps(key)); (A / 'by-numbers.json').write_text(json.dumps(numb)); print(len(key), 'cells on', (len(cells) + 1) // 2, 'sheets; alike by numbers', len(numb))
else:
    key = json.loads((A / 'key.json').read_text()); an = json.loads(pathlib.Path(sys.argv[2]).read_text()); T = {}; seen_ = {}; ck = {}
    for b in sorted(key, key=lambda b: b['n']):
        s, why = an[str(b['n'])]; two = b['two']; new = b['pair'][1]; v = 'alike' if s == '-' else ('nearer' if two['AB'.index(s)] == new else 'farther')
        if b['check'] in ('blur', 'light'): v = 'found' if s != '-' and 'AB'.index(s) != b['side'] else 'MISSED'
        elif b['check'] == 'same': v = 'found' if s == '-' else 'MISSED'
        k = (b['c'], '/'.join(b['pair']), b['x'], b['y'])
        if b['check'] == 'again': v = (v, k)
        else: seen_[k] = v if not b['check'] else seen_.get(k)
        if b['check']: ck.setdefault(b['check'], []).append(v)
        else: g = 'largest' if b['kind'] in ('light', 'fine') else b['kind']; t = T.setdefault((b['c'], '/'.join(b['pair'])), {}).setdefault(g, dict(nearer=0, alike=0, farther=0, numbers=0)); t[v] += 1
        print(b['n'], *k, b['kind'], b['check'], 'shots', b['s1'], b['s2'], '|', v if isinstance(v, str) else v[0], '|', why)
    ck['again'] = ['found' if v == seen_[k] else f'MISSED {v} was {seen_[k]}' for v, k in ck.get('again', [])]
    for d in json.loads((A / 'by-numbers.json').read_text()): g = 'largest' if d['kind'] in ('light', 'fine') else d['kind']; T.setdefault((d['c'], '/'.join(d['pair'])), {}).setdefault(g, dict(nearer=0, alike=0, farther=0, numbers=0))['numbers'] += 1
    print('CHECKS', ck); [print(*k, g, v) for k, t in sorted(T.items()) for g, v in t.items()]
