"""The six sheets for the picture's owner and the one try at the slab, checked by my own lines. Numbers only, nothing written.

    python -B sheets.py owner SHEETS FINAL.tif      the squares against the file px for px, three times, the planes of the shots, and how the thing stands apart
    python -B sheets.py try TRY-WHICH.png TRY.json  the slab with and without mend 50, from the kept page of cells and the kept light before the look"""
import sys
sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard
memguard.limit(2.5)
import contextlib
import io
import json
import cv2
import numpy as np
from PIL import Image
sys.path.insert(0, r'C:\strehl-scratch\impl\wt\qf-lines-E-read\scripts')

PLACES = [('1-blocks', 'one', 4063, 4799, (143, 144)), ('2-ribs', 'one', 4108, 4590, (141, 142)), ('3-strokes', 'two', 2230, 2998, (124, 125)), ('4-specks', 'two', 2209, 3070, (124, 125)),
          ('5-slab', 'two', 2317, 2384, (112, 113)), ('6-beads', 'one', 4396, 4188, (130, 131))]
STORE = {'one': 'scarab', 'two': '300be2a2eb35247acef07706'}
G = 'G:/strehl-work/'
read = lambda f: np.array(Image.open(f).convert('RGB'))
fine = lambda v: cv2.GaussianBlur(v, (0, 0), .7) - cv2.GaussianBlur(v, (0, 0), 2.5)
grain = lambda v: v - cv2.GaussianBlur(v, (0, 0), 1.)
same = lambda a, b: float(np.corrcoef(a.ravel(), b.ravel())[0, 1])


def window(name):
    import bench
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        return bench.window(G + 'tb3-window/store3/' + STORE[name]).wide


def owner(folder, tif):
    import tifffile
    file = tifffile.imread(tif)
    print('the file', file.shape, file.dtype)
    wide = {n: window(n) for n in STORE}
    for name, wn, x, y, pair in PLACES:
        s = read(f'{folder}/{name}.png')
        one = [s[140:340, 12 + 212 * k:212 + 212 * k] for k in range(3)]
        three = [s[382 + 646 * k:982 + 646 * k, 24:624] for k in range(3)]
        cut = file[y - 100:y + 100, x - 100:x + 100]
        print('\n' + name, s.shape, '| px of the finished square off the file:', int((one[0] != np.uint8(cut >> 8)).any(-1).sum()),
              '| px of the threefold off a plain repeat:', [int((b != np.repeat(np.repeat(a, 3, 0), 3, 1)).any(-1).sum()) for a, b in zip(one, three)])
        w = wide[wn]
        x0, y0 = w.where(0, 0)
        i, j = y + 181 - 100 - y0, x - 44 - 100 - x0
        A, B = (np.float32(one[k]) for k in (1, 2))                              # each shot by its own grain on the skin, against the kept planes round it
        dark = cv2.GaussianBlur((A + B).max(-1) / 2, (0, 0), 2) < 170
        P = {p: np.sqrt(np.maximum(np.array(w.planes[w.numbers.index(p)][i:i + 200, j:j + 200, 1], np.float32), 0) + 4.5) for p in range(pair[0] - 5, pair[1] + 6)}
        for lab, v in zip(pair, (A, B)):
            got = {p: round(same(grain(v[..., 1])[dark], grain(P[p])[dark]), 2) for p in P}
            best = sorted(got, key=got.get)[::-1]
            print('  shot', lab, 'has the grain of plane', best[0], got[best[0]], 'then', best[1], got[best[1]])
        t = np.s_[86:114, 86:114]
        f = [np.float32(v) for v in one]
        g = [fine(v.mean(2)) for v in f]
        print('  between the ticks, mean colour finished and shots:', [np.round(v[t].reshape(-1, 3).mean(0)).astype(int).tolist() for v in f])
        print('  between the ticks, likeness of fine detail: shot to shot', round(same(g[1][t], g[2][t]), 2), '| finished to each shot', [round(same(g[0][t], g[k][t]), 2) for k in (1, 2)])
        print('  the whole square, the same:', round(same(g[1], g[2]), 2), [round(same(g[0], g[k]), 2) for k in (1, 2)])
        both = (f[1] + f[2]) / 2
        lone = np.abs(f[1] - f[2]).max(-1)
        d = np.abs(cv2.GaussianBlur(f[0] - both, (0, 0), 1.)).max(-1)
        print('  steps the finished lies off the mean of the shots, blur 1 px: between the ticks median', round(float(np.median(d[t])), 1), 'most', round(float(d[t].max()), 1),
              '| whole square median', round(float(np.median(d)), 1), 'most', round(float(d.max()), 1), '| share of the square further off than the ticks\' most:', round(float((d > d[t].max()).mean()), 3))
        print('  grain, shot against shot, median steps', round(float(np.median(lone)), 1), '| strength of fine detail finished / shots: whole', round(float(g[0].std() / np.mean([g[1].std(), g[2].std()])), 2), 'ticks', round(float(g[0][t].std() / np.mean([g[1][t].std(), g[2][t].std()])), 2))
        skin = (np.abs(cv2.GaussianBlur(np.float32(one[1]), (0, 0), 3) - np.float32([125, 65, 25])).max(-1) < 45)
        print('  finished less the shots over the skin of the square, red green blue:', np.round((np.float32(one[0]) - (np.float32(one[1]) + np.float32(one[2])) / 2)[skin].mean(0), 1).tolist(), 'px', int(skin.sum()))


def side(v):
    """Where the patch ends to the right, row by row: the column at which the green light has fallen half way from the patch to the skin. How far it wanders, over the rows that the patch has."""
    g = cv2.GaussianBlur(v[..., 1], (1, 3), 0)
    out = []
    for r in range(17, 43):
        inside, skin = np.median(g[r, 14:26]), np.median(g[r, 42:50])
        half = (inside + skin) / 2
        c = next((q for q in range(24, 46) if g[r, q] < half), None)
        out.append(np.nan if c is None else c - (half - g[r, c]) / max(g[r, c - 1] - g[r, c], 1e-3))
    return np.array(out)


def tried(page, record):
    p = read(page)
    names = ['file', 'no mend', 'less 13', 'less 50', 'less 72', 'shot 112', 'shot 113']
    c = {n: np.float32(p[27 + 220 * (k // 4):27 + 220 * (k // 4) + 180:3, 6 + 190 * (k % 4):6 + 190 * (k % 4) + 180:3]) for k, n in enumerate(names)}
    sheet = np.float32(read(G + 'qf-n7/for-the-owner/5-slab.png')[140:340, 12:212][70:130, 70:130])
    print('the cell of the file off the owner\'s sheet, px over one step:', int((np.abs(sheet - c['file']).max(-1) > 1).sum()))
    for n in names[1:]:
        d = np.abs(c[n] - c['file']).max(-1)
        s = side(c[n])
        print(n, 'px over 10 steps off the file', int((d > 10).sum()), 'most', d.max(), '| the right side: column', round(float(np.nanmedian(s)), 1), 'wanders by', round(float(np.nanstd(np.diff(s))), 2))
    s = side(c['file'])
    print('file | the right side: column', round(float(np.nanmedian(s)), 1), 'wanders by', round(float(np.nanstd(np.diff(s))), 2))
    print('row by row from 17: column of the side, and its steepest step in green, a px')
    for n in ('file', 'less 50', 'shot 112', 'shot 113'):
        g = c[n][..., 1]
        print(n, np.round(side(c[n]), 1).tolist(), '| steps', [int(-np.diff(g[r, 26:42]).min()) for r in range(17, 43)])
        raw = np.abs(np.diff(c[n].mean(-1), axis=1))
        for bar in (8, 10, 12, 14, 16):
            m = raw > bar
            runs = [(max((len(t) for t in ''.join('x' if o else ' ' for o in m[:, q]).split()), default=0), q) for q in range(26, 41)]
            print('   longest run of rows with a step over', bar, 'in one column (rows, column):', max(runs))
    k = json.load(open(record, encoding='utf-8'))['numbers']
    fell = k['4.5 the candidate for the file']['fell and is real']
    spots = []
    for v in fell:
        near = next((q for q in spots if np.hypot(q[0] - v[0], q[1] - v[1]) <= 3), None)
        (near[2].append(v) if near else spots.append((v[0], v[1], [v])))
    print(len(fell), 'lights named,', len(spots), 'places; px from the slab\'s side', [round(float(np.hypot(q[0] - 2273, q[1] - 2565))) for q in spots])
    z = np.load(G + 'qf-mends/out/light-two.npz')
    x0, y0 = (int(v) for v in z['at'])
    light, laid = z['light'], z['laid']
    before = np.load(G + 'qf-mends/store/through/green-scarab-a2-af04061c57ee-8ccb7fcf3872d7/up-clean.npy', mmap_mode='r')
    w = window('two')
    a0, b0 = w.where(0, 0)
    yy, xx = np.mgrid[-9:10, -9:10]
    ring = (np.hypot(yy, xx) > 5) & (np.hypot(yy, xx) < 9)

    def height(v, q):
        """The brightest px within 2 px, over the middle light of the ring from 5 to 9 px, as a share of that light."""
        v = np.float32(v)[..., q]
        return round(float(v[7:12, 7:12].max() / np.median(v[ring]) - 1), 2)

    print('light before the look, share over its ring: x, y, colour | with the mend, without it | planes 110 to 115')
    for x, y, group in spots:
        q = ('red', 'green', 'blue').index(group[0][2])
        cut = lambda v, u, r: v[y - r - 9:y - r + 10, x - u - 9:x - u + 10]
        print(x, y, group[0][2], '|', height(cut(light, x0, y0), q), height(before[y - 9:y + 10, x - 9:x + 10], q), '|', [height(cut(w.planes[w.numbers.index(n)], a0, b0), q) for n in range(110, 116)], 'laid', round(float(laid[y - y0, x - x0]), 2))


{'owner': owner, 'try': tried}[sys.argv[1]](*sys.argv[2:])
