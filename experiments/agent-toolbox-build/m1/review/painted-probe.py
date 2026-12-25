"""A painted answer through a chat of my own, handed to `read` as it came. The truth is drawn here, by no code of the bench.

    python painted-probe.py <an empty folder of your own>        (BENCH_PROGRAM and BENCH_HISTORY set, BENCH_LOCKS not)
"""
import contextlib, io, math, os, pathlib, random, re, shutil, sys, textwrap
HERE = pathlib.Path(__file__).resolve()
room = pathlib.Path(sys.argv[1])
shutil.rmtree(room, ignore_errors=True)
(room / 'store').mkdir(parents=True)
os.environ['BENCH_STORE'] = str(room / 'store')
sys.path.insert(0, str(HERE.parents[4] / 'scripts'))
import cv2
import numpy as np
from bench import *
from bench import painted

SIZE = 6444, 8412


def truth(strokes, size, up=4):
    """Strokes drawn at four times the size with whole discs and quadrilaterals, then averaged: 0 to 1."""
    w, h = size
    out = np.zeros((h, w), np.float32)
    for rub, k, pts in strokes:
        r, p = 2 ** (k / 4), np.asarray(pts, float)
        lo = np.maximum(np.floor(p.min(0) - r - 2), 0).astype(int)
        hi = np.minimum(np.ceil(p.max(0) + r + 2), size).astype(int)
        if (hi <= lo).any():
            continue
        u = up if np.prod(hi - lo) < 4e6 else 1                 # a large one at its own size, with soft edges
        big = np.zeros(((hi - lo)[1] * u, (hi - lo)[0] * u), np.uint8)
        q = (p - lo) * u - .5
        for a in q:
            cv2.circle(big, tuple(np.round(a * 256).astype(int).tolist()), int(round(r * u * 256)), 255, -1, cv2.LINE_AA, 8)
        for a, b in zip(q[:-1], q[1:]):
            d = b - a
            n = np.array([-d[1], d[0]]) / max(np.hypot(*d), 1e-9) * r * u
            cv2.fillConvexPoly(big, np.round(np.array([a + n, b + n, b - n, a - n]) * 256).astype(int), 255, cv2.LINE_AA, 8)
        one = cv2.resize(big, tuple(int(v) for v in hi - lo), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
        part = out[lo[1]:hi[1], lo[0]:hi[0]]
        part[...] = np.minimum(part, 1 - one) if rub else np.maximum(part, one)
    return out


def walk(*pts, step=11., shake=1.2, seed=3):
    rng, out = np.random.default_rng(seed), []
    for a, b in zip(pts[:-1], pts[1:]):
        n = max(2, int(math.dist(a, b) / step))
        out += [(a[0] + (b[0] - a[0]) * i / n + rng.normal(0, shake), a[1] + (b[1] - a[1]) * i / n + rng.normal(0, shake)) for i in range(n)]
    return out + [pts[-1]]


ring = [(3000 + 420 * math.cos(t), 4000 + 420 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 180)]
wing = walk(*[p for i, y in enumerate(range(2000, 5200, 150)) for p in (((900, y), (2800, y + 60)) if i % 2 else ((2800, y), (900, y + 60)))], step=30, shake=5)
everything = walk(*[p for i, y in enumerate(range(-100, 8600, 300)) for p in (((-90, y), (6530, y)) if i % 2 else ((6530, y), (-90, y)))], step=60, shake=8)
DRAWN = {
    'a dot of 3 px': [(False, 2, [(5012.4, 733.7)])],
    'a dot of 1 px': [(False, 0, [(5012.4, 733.7)])],
    'a hairline': [(False, 3, walk((1200, 900), (1650, 2400), (1500, 3600), seed=8))],
    'a wing': [(False, 27, wing)],
    'a ring with a hole': [(False, 28, ring), (True, 24, [(3000, 4000), (3040, 4010)]), (True, 22, ring[40:60])],
    'two places far apart': [(False, 12, walk((60, 40), (180, 90)), ), (False, 12, walk((6300, 8300), (6400, 8390)))],
    'everything': [(False, 30, everything)],
    'a scribble of 60 strokes': [(False, 14 + i % 5, walk((900 + 37 * i, 5200 + 90 * (i % 7)), (1300 + 31 * i, 5600 + 80 * (i % 5)), (1000 + 40 * i, 6100), seed=i)) for i in range(60)],
}


def quiet(f, *a, **k):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        r = f(*a, **k)
    return r, out.getvalue()


S, _ = quiet(stack, 'made')
row, _ = quiet(offer, S, ['plain', develop(S, {'exposure': .3})], ask='Which?', size=100)
note = row._all
mark = note['mark']
import json
file = row.folder / 'choice.json'
file.write_text(json.dumps(note | {'size': list(SIZE)}), 'utf-8')          # the frame of a real picture
clean = file.read_text('utf-8')


def text_of(strokes, words=''):
    return 'Offer 1: B, painted\n' + (words + '\n' if words else '') + painted.pack(strokes, mark, 'B', SIZE)


print('(a) what comes back, as a share of what was painted, against a drawing of my own')
for name, strokes in DRAWN.items():
    t = text_of(strokes)
    letter, back = painted.unpack(t, mark, SIZE)
    want, got = truth(strokes, SIZE), painted.drawn(back, SIZE)
    of_painted, of_frame = np.abs(want - got).sum() / want.sum(), np.abs(want - got).mean()
    raster = np.abs(want - painted.drawn(strokes, SIZE)).sum() / want.sum()
    print(f'  {name:26s} {of_painted:.4f} of the painted, {of_frame:.7f} of the frame; the same strokes never packed {raster:.4f}; '
          f'painted {int(want.sum()):>9d} px; {len(t)} signs', flush=True)


# ---- a chat of my own ----
def wrap60(t):
    return '\n'.join(q for line in t.split('\n') for q in (textwrap.wrap(line, 60, break_long_words=True) or ['']))


def wrap_in_word(t, n=23):
    flat = t.replace('\n', ' ')
    return '\n'.join(flat[i:i + n] for i in range(0, len(flat), n))


def drop(n):
    def f(t):
        q = t.split('\n')
        k = {'first': 0, 'mark': 1, 'last': len(q) - 1}.get(n, 2 + (len(q) - 3) // 2)
        return '\n'.join(q[:k] + q[k + 1:])
    return f


KEEPS = {
    'wrapped at 60': wrap60, 'wrapped inside groups': wrap_in_word, 'hyphens where it wraps': lambda t: wrap_in_word(t).replace('\n', '-\n'),
    'curled quotes round it': lambda t: '\u201c' + t + '\u201d', 'blanks at the ends stripped': lambda t: '\n'.join(q.strip() for q in t.split('\n')),
    'pasted twice': lambda t: t + '\n' + t, 'pasted twice, no line between': lambda t: t + t, 'zero-width blanks': lambda t: t.replace(' ', ' \u200b'),
    'time and name before each line': lambda t: '\n'.join(f'[20:31, 24/12] Ann: {q}' for q in t.split('\n')),
    'one message a line, with a time': lambda t: '\n20:31\n'.join(t.split('\n')),
    'as code': lambda t: '```\n' + t + '\n```', 'web page': lambda t: '<p>' + t.replace('\n', '<br>') + '</p>',
}
SPOILS = {
    'one line dropped': drop('mid'), 'the line PAINTED dropped': drop('mark'), 'the last line dropped': drop('last'), 'the first line dropped': drop('first'),
    'the end cut off, half': lambda t: t[:len(t) // 2], 'cut after the first line': lambda t: t.split('\n')[0], 'cut in the first group': lambda t: t[:33], 'cut before the word painted': lambda t: t[:10], 'cut in the word painted': lambda t: t[:15], 'the first form, cut': lambda t: 'Offer 1: B',
    'cut inside PAINTED': lambda t: t[:24], '..Read more': lambda t: t[:60] + '\u2026 Read more', 'the middle folded': lambda t: t[:50] + ' [...] ' + t[-40:],
    'O for 0': lambda t: 'Offer 1: B, painted\n' + t.split('\n', 1)[1].replace('0', 'O'), 'one 0 as O': lambda t: 'Offer 1: B, painted\nPAINTED' + t.split('PAINTED', 1)[1].replace('0', 'O', 1),
    'two pastes run into each other': lambda t: t[:len(t) // 2] + t, 'only the two marks left': lambda t: 'Offer 1: B, painted\nPAINTED\nEND OF PAINTING',
}


def handed(t):
    file.write_text(clean, 'utf-8')
    try:
        _, said = quiet(row.read, t)
    except Exception as e:
        return f'REFUSED {type(e).__name__}', None, ''
    a = row.answers[-1]
    return ('mask' if a.get('painted') else 'damaged' if a.get('damaged') else 'said to be missing' if a.get('lost') and 'MISSING' in said else 'NOTHING SAID') + f', chose {a["letter"]}', a, said


print('(a) through a chat')
for title, ways, ones in (('should come through', KEEPS, DRAWN), ('should be called damaged', SPOILS, DRAWN)):
    for way, f in ways.items():
        got = {}
        for name in ones:
            strokes = DRAWN[name]
            t = f(text_of(strokes))
            word, a, _ = handed(t)
            if a and a.get('painted') and painted.unpack(a['words'], mark, SIZE)[1] != painted.unpack(text_of(strokes), mark, SIZE)[1]:
                word = 'A WRONG MASK'
            got.setdefault(word, []).append(name)
        print(f'  {title}: {way:34s} ' + '; '.join(f'{k}: {len(v)}{"" if len(got) == 1 else " (" + ", ".join(v) + ")"}' for k, v in got.items()), flush=True)

rng = random.Random(5)
wrong = silent = total = 0
kinds = {}
for name in ('a dot of 3 px', 'a hairline', 'a ring with a hole', 'two places far apart'):
    t = text_of(DRAWN[name])
    right = painted.unpack(t, mark, SIZE)
    body = [i for i, c in enumerate(t) if i > t.index('PAINTED') + 7 and i < t.index('END OF') and c.isalnum()]
    for _ in range(4000):
        s, how = list(t), rng.choice(('one other', 'two others', 'two changed places', 'one lost', 'one doubled', 'a run lost'))
        i, j = rng.choice(body), rng.choice(body)
        if how == 'one other': s[i] = rng.choice(painted.SIGNS)
        elif how == 'two others': s[i], s[j] = rng.choice(painted.SIGNS), rng.choice(painted.SIGNS)
        elif how == 'two changed places': s[i], s[j] = s[j], s[i]
        elif how == 'one lost': s[i] = ''
        elif how == 'one doubled': s[i] *= 2
        else: s[min(i, j):min(i, j) + rng.randint(2, 40)] = ''
        spoilt = ''.join(s)
        if re.sub(r'\W', '', spoilt) == re.sub(r'\W', '', t):
            continue
        total += 1
        try:
            back = painted.unpack(spoilt, mark, SIZE)
        except painted.Damaged:
            continue
        except LookupError:
            kinds['another offer'] = kinds.get('another offer', 0) + 1
            continue
        if back is None:
            silent += 1
            kinds[how + ' silent'] = kinds.get(how + ' silent', 0) + 1
        elif back != right:
            wrong += 1
print(f'(a) spoiled by chance: {total} texts, a wrong mask {wrong}, nothing said {silent}, {kinds}')
