"""The conclusions of the lane qf-r3, asked by my own lines: no program of the lane is run, the kept light and the finish's own last row alone are read.

    python -B after.py same     restored merge against file at every asked place; and is the restored merge itself free of hand's work: the kept folds with the glint layer laid on, against it
    python -B after.py blur     what the last row's blur hides, asked of the specks that are there WITHOUT it
    python -B after.py colours  the asked specks in all three colours; the lane follows the one colour in which the shot stood highest
    python -B after.py sides    the two straight sides"""
import os
import sys
sys.argv, word = ['before.py', 'none'], sys.argv[1]
HERE = os.path.dirname(os.path.abspath(__file__))
exec(open(os.path.join(HERE, 'before.py'), encoding='utf-8').read().rsplit('\n{', 1)[0])
import json
KEPT = G + 'qf-mends/store/through/green-scarab-a2-af04061c57ee-8ccb7fcf3872d7/'
os.environ['REMAKE_WORK'] = KEPT
sys.path.insert(0, r'C:\strehl-scratch\impl\wt\qf-lines-E-read\finishes\green-scarab-a2')
import finals
import light as finish
import tifffile

alpha = np.load(KEPT + 'alpha.npy', mmap_mode='r')
file = np.load(G + 'qf-mends/out/finished-both-5.npy', mmap_mode='r')
mix = np.rot90(tifffile.memmap(G + 'qf-scarabglints/mixed-final/master.tiff', mode='r'), 1)
WIDE = np.load(KEPT + 'wide-90.npy')
CORNER = {}


class At:
    def __init__(self, v, i, j):
        self.v, self.i, self.j = v, i, j

    def __getitem__(self, c):
        return self.v[c[0].start - self.i:c[0].stop - self.i, c[1].start - self.j:c[1].stop - self.j]


def look(v, i, j, n, quiet=True):
    """The last row over n x n px of the merge from row i, column j; v holds 43 px more on each side."""
    M = finish.Master.__new__(finish.Master)
    M.K, M.fields, (M.H, M.W) = 1., {finals.A['wide']: WIDE}, alpha.shape
    M.v, M.a = At(np.float32(v), i - 43, j - 43), At(np.array(alpha[i - 43:i + n + 43, j - 43:j + n + 43]), i - 43, j - 43)
    return np.float32((M.window(i, i + n, j, j + n, finals.A if quiet else finals.A | {'quiet': 0.}) * 65535 + .5).astype(np.uint16)) / 257


def wide(name):
    import bench
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        return bench.window(G + 'tb3-window/store3/' + {'one': 'scarab', 'two': '300be2a2eb35247acef07706'}[name]).wide


ASKED = [('place 1', 'one', 4063, 4799, 13), ('place 2', 'one', 4108, 4590, 12), ('place 3', 'two', 2230, 2998, 17), ('place 4', 'two', 2211, 3076, 10), ('place 5', 'two', 2317, 2384, 14), ('place 6', 'one', 4405, 4192, 10),
         ('mark', 'one', 4463, 4194, 15), ('patch', 'one', 4022, 4638, 17), ('sides', 'two', 2151, 3079, 17)]


def same():
    some = ASKED + [(c['what'], c['window'], *c['at'], 10) for c in json.load(open(G + 'qf-r3/local/deck.json', encoding='utf-8'))['cards'] if c['what'].startswith(('lot', 'joined'))]
    at0 = {'one': None, 'two': None}
    for n in at0:
        w = wide(n)
        a, b = w.where(0, 0)
        kept = np.load(f'{G}qf-r3/local/agree/{n}-with.npy', mmap_mode='r')
        base = np.load(f'{G}qf-mends/out/base-{n}.npy', mmap_mode='r')
        off = (w.shape[0] - base.shape[0]) // 2, (w.shape[1] - base.shape[1]) // 2
        # where the kept merge begins is found and not taken: the corner at which it lies on the master
        best = None
        for q in ((a, b), (a + 256, b), (a, b + 256), (a + 256, b + 256), (a + off[1], b + off[0])):
            c = np.array(mix[q[1] + 300:q[1] + 340, q[0] + 300:q[0] + 340], np.float32)
            d = float(np.abs(c - kept[300:340, 300:340]).mean()) if c.shape == (40, 40, 3) else 9e9
            best = min(best or (9e9,), (d, q))
        at0[n] = best[1], kept
        print(n, 'the window', (a, b), w.shape[::-1], 'the kept merge begins at', best)
    for what, n, x, y, r in some:
        (x0, y0), kept = at0[n]
        i, j = y + 181 - 50, x - 44 - 50
        m = look(np.array(mix[i - 43:i + 143, j - 43:j + 143]), i, j, 100)
        f = np.float32(file[i - 181 + 0:i - 181 + 100, j:j + 100]) / 257
        s = np.s_[50 - r:50 + r, 50 - r:50 + r]
        d = np.abs(m - f).max(-1)
        k = kept[i - 43 - y0:i + 143 - y0, j - 43 - x0:j + 143 - x0]
        e = np.abs(look(np.array(k), i, j, 100) - m).max(-1) if k.shape == (186, 186, 3) else np.full((100, 100), np.nan)
        hm, hf = heights(m)[1], heights(f)[1]
        h = lambda v: round(float(v[49:52, 49:52].max()), 1)
        print(what, (x, y), '| restored against file, px over one level of 16 bits', int((d[s] > 1.5 / 257).sum()), 'most', round(float(d[s].max()), 3), 'in 100 px', round(float(d.max()), 1), '| folds with the layer against restored, most in the box', round(float(e[s].max()), 2),
              '| height in the middle, restored and file', h(hm), h(hf))


def blur():
    """In sample tiles, specks of both sharp shots found with the blur OFF: how high they stand with it, in the shots and what of the finder's floor they cross."""
    rows, M = [], matrix()
    for n in ('one', 'two'):
        w = wide(n)
        x0, y0 = w.where(0, 0)
        base = np.load(f'{G}qf-mends/out/base-{n}.npy', mmap_mode='r')
        z = np.load(f'{G}qf-r3/local/pairs-{n}.npz')
        some = [(int(k), int(x), int(y)) for (x, y), k in zip(z['at'], z['first']) if k >= 0]
        for q in sorted(np.random.default_rng(601).permutation(len(some))[:150], key=lambda q: some[q][0]):
            k, x, y = some[q]
            i, j = y - 18, x - 18
            cut = lambda k: np.array(w.planes[k][i - 43 - y0:i + 119 - y0, j - 43 - x0:j + 119 - x0], np.float32)
            L = [cut(k), cut(k + 1)]
            if L[0].shape != (162, 162, 3):
                continue
            L = [np.float32(v @ M) for v in L]
            off, on = ([look(v, i, j, 76, quiet=s) for v in L] for s in (False, True))
            ho, hn = [heights(v)[1] for v in off], [heights(v)[1] for v in on]
            ta, tb = tops(off[0], 30)[0], tops(off[1], 30)[0]
            for a, b in pairs(ta, tb):
                if 18 <= a[0] < 58 and 18 <= a[1] < 58:
                    c = lambda h, p: float(h[p[0] - 1:p[0] + 2, p[1] - 1:p[1] + 2, p[3]].max())
                    rows.append((min(a[2], b[2]), min(c(hn[0], a), c(hn[1], b)), float(np.median(on[0][a[0] - 3:a[0] + 4, a[1] - 3:a[1] + 4].max(-1)))))
    v = np.array(rows)
    print('specks of 30 steps or more without the blur, 300 tiles:', len(v))
    print('with it: under four fifths', int((v[:, 1] < .8 * v[:, 0]).sum()), '| under a half', int((v[:, 1] < .5 * v[:, 0]).sum()), '| under the floor of 30', int((v[:, 1] < 30).sum()))
    for lo, hi in ((30, 40), (40, 60), (60, 999)):
        s = (v[:, 0] >= lo) & (v[:, 0] < hi)
        print('   height without it', lo, 'to', hi, ':', int(s.sum()), 'specks, under four fifths', int((v[s, 1] < .8 * v[s, 0]).sum()))


def matrix():
    """Camera colours to the master's, by least squares over window two's kept folds, from the px that the restoration changes least. One camera, so one matrix for both windows."""
    A, B = (np.array(np.load(p, mmap_mode='r')[::7, ::7], np.float64).reshape(-1, 3) for p in (G + 'qf-mends/out/base-two.npy', G + 'qf-r3/local/agree/two-without the layer.npy'))
    ok = np.isfinite(B).all(1) & (A.max(1) > 0)
    for _ in range(12):
        M = np.linalg.lstsq(A[ok] / B[ok].max(1)[:, None], B[ok] / B[ok].max(1)[:, None], rcond=None)[0]
        e = np.abs(A @ M - B).max(1) / np.maximum(B.max(1), 1e-9)
        ok &= e <= max(np.quantile(e[ok], .9), 1e-6)
    print('colour matrix fitted on', int(ok.sum()), 'px, the most that one is off, as a share of its light', round(float(e[ok].max()), 6))
    return np.float32(M)


def colours():
    """The asked specks in every colour and every state; and all that the lane's list calls lost in the file, by every colour in which they stand 20 steps in both shots: under a quarter in all, or four fifths and more in one."""
    M, card = matrix(), json.load(open(G + 'qf-r3/local/deck.json', encoding='utf-8'))['cards']
    top = lambda h, q=None: h[49:52, 49:52].reshape(-1, 3).max(0) if q is None else float(h[49:52, 49:52, q].max())
    for n in ('one', 'two'):
        w = wide(n)
        x0, y0 = w.where(0, 0)
        base = np.load(f'{G}qf-mends/out/base-{n}.npy', mmap_mode='r')
        bx, by = {'one': (3840, 4172), 'two': (512, 1920)}[n]
        cut = lambda v, i, j, a, b: np.array(v[i - 43 - b:i + 143 - b, j - 43 - a:j + 143 - a], np.float32)
        for c in card:
            if c.get('window') != n or c.get('group') != 'asked' or c['kind'] != 'speck':
                continue
            i, j = c['at'][1] + 181 - 50, c['at'][0] - 44 - 50
            k = list(w.numbers).index(c['pair'][0])
            S = {'shot 1': cut(w.planes[k], i, j, x0, y0) @ M, 'shot 2': cut(w.planes[k + 1], i, j, x0, y0) @ M, 'bare': cut(base, i, j, bx, by) @ M, 'restored': cut(mix, i, j, 0, 0)}
            print(c['what'], c['at'], '| red, green, blue |', ' | '.join(f"{q} {' '.join(str(int(round(float(z)))) for z in top(heights(look(v, i, j, 100))[1]))}" for q, v in S.items() if v.shape == (186, 186, 3)))
        some = json.load(open(f'{G}qf-r3/local/specks-{n}.json', encoding='utf-8'))['specks']
        for word, some in (('lost', [p for p in some if p['file'] < min(p['shots']) / 2]), ('kept', [p for p in some if p['file'] >= min(p['shots']) * .8][::40])):
            told = {q: {'gone': 0, 'a colour of it holds': 0, 'between': 0} for q in ('there', '12 px aside')}
            for p in some:
                i, j, k = p['at'][1] + 181 - 50, p['at'][0] - 44 - 50, list(w.numbers).index(p['pair'][0])
                S = [cut(w.planes[k + q], i, j, x0, y0) @ M for q in (0, 1)]
                if S[0].shape != (186, 186, 3):
                    continue
                low = np.minimum(*(top(heights(look(v, i, j, 100))[1]) for v in S))
                f = heights(np.float32(file[i - 181:i - 81, j:j + 100]) / 257)[1]
                own = low >= 20                                                  # the colours in which it stands in both shots
                for q, (a, b) in (('there', (0, 0)), ('12 px aside', (12, 0))):
                    s = f[49 + a:52 + a, 49 + b:52 + b].reshape(-1, 3).max(0)[own] / low[own]
                    told[q]['gone' if (s < .25).all() else 'a colour of it holds' if (s >= .8).any() else 'between'] += 1
            print(n, word, len(some), told)


def sides():
    """The two straight sides from the corner 2139,3067: restored against file along 24 px and along 60 px, 2 px to each side of them."""
    i, j = 3067 + 181 - 50, 2139 - 44 - 50
    m = look(np.array(mix[i - 43:i + 143, j - 43:j + 143]), i, j, 100)
    d = np.abs(m - np.float32(file[i - 181:i - 81, j:j + 100]) / 257).max(-1)
    for word, s in (('top, 24 px', np.s_[48:53, 50:74]), ('left, 24 px', np.s_[50:74, 48:53]), ('top, 45 px', np.s_[48:53, 50:95]), ('left, 45 px', np.s_[50:95, 48:53])):
        print(word, '| the most that differs, in steps', round(float(d[s].max()), 3))


{'same': same, 'blur': blur, 'colours': colours, 'sides': sides}[word]()
