"""The count of the animal's light gone black, on made animals whose true outline is known.

    python outline-probe.py <an empty folder of your own>       (BENCH_PROGRAM set, BENCH_LOCKS not)

1200 x 1800 px, so one step of the outline is 2 px and 200 px of a real frame are 38 here. Dim parts are planted at 1.1 times
the ground's light, which the ground key takes. The truth is counted inside the drawn outline.
"""
import contextlib, io, os, pathlib, re, shutil, sys
HERE = pathlib.Path(__file__).resolve()
room = pathlib.Path(sys.argv[1])
shutil.rmtree(room, ignore_errors=True)
(room / 'store').mkdir(parents=True)
os.environ['BENCH_STORE'] = str(room / 'store')
sys.path.insert(0, str(HERE.parents[4] / 'scripts'))
import cv2
import numpy as np
from bench import *
from bench.look import _bare, outline
from bench.small import write

W, H = 1200, 1800
y, x = np.mgrid[0:H, 0:W].astype(np.float32)
GROUND = np.array([.0006, .0007, .0008], np.float32)


def grain(r, s):
    g = cv2.GaussianBlur(r.normal(size=(H, W)).astype(np.float32), (0, 0), s)
    return g / g.std()


def ellipse(cx, cy, a, b):
    return np.hypot((x - cx) / a, (y - cy) / b) < 1


def picture(animal, dim, ground=GROUND, skin=.03, rough=.3, mirror=(620, 900)):
    r = np.random.default_rng(7)
    a = ground * (1 + .03 * grain(r, 1))[..., None]
    lit = np.array([1, 1.2, .8], np.float32) * skin * np.exp(rough * grain(r, 1.5) + .2 * grain(r, 8))[..., None]
    a = np.where(animal[..., None], lit, a)
    a = np.where(ellipse(*mirror, 85, 85)[..., None], np.array([.42, .1, .5], np.float32) * (1 + .1 * grain(r, 2))[..., None], a)
    a = np.where((dim & animal)[..., None], ground * 1.1 * (1 + .03 * grain(r, 1.2))[..., None], a)
    a = cv2.GaussianBlur(a.astype(np.float32), (0, 0), .7)
    return a


def case(name, animal, dim, **k):
    file = write(room / name / 'one.tiff', picture(animal, dim, **k))
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        S = stack(file)
        S.turn = 1
        p = develop(S, {'exposure': .7})
        shown = np.asarray(p.whole()).max(2)
        if _bare(p) is None:
            sys.stderr.write(f'{name}: no ground key, so nothing goes black\n')
            return
        light = np.asarray(_bare(p).whole()).max(2)
        from bench.look import gone_black
        said = gone_black(p)
        first, second, why = outline(S)
    up = lambda m: cv2.resize(np.asarray(m), None, fx=m.step, fy=m.step, interpolation=cv2.INTER_NEAREST)
    m = np.zeros((H, W), bool)
    u = up(first) > .5
    m[:u.shape[0], :u.shape[1]] = u[:H, :W]
    lit = light >= 8 * 257
    gone = lit & (shown <= 2 * 257 + 128)
    truth = 100 * (gone & animal).sum() / max(1, (lit & animal).sum())
    words = next((s for s in said if s.startswith('DIM')), '')
    figure = re.search(r'BLACK: ([\d.]+) %', words)
    tail = 'cut' if 'frame cuts' in words else ''
    ours = 'NO SHARE: ' + why if 'No share' in words and why else 'NO SHARE, two answers' if 'No share' in words else \
        figure[1] + ' %' if figure else 'nothing'
    ground = next((re.search(r'in (\d+) place', s)[1] for s in said if 'round that' in s), '0')
    print(f'{name:34s} true {truth:6.2f} %  said {ours:22s} {tail:4s} animal {100 * animal.mean():3.0f} % drawn {100 * m.mean():3.0f} %, '
          f'drawn on ground {100 * (m & ~animal).sum() / animal.sum():5.2f} %, missed {100 * (animal & ~m).sum() / animal.sum():5.2f} %; ground {ground} places',
          flush=True)


none = np.zeros((H, W), bool)
body = lambda cx=600, cy=900, a=380, b=700: ellipse(cx, cy, a, b)
spots = lambda s, *at: np.any([ellipse(cx, cy, s, s) for cx, cy in at], 0)
inside = spots(24, (500, 700), (700, 760), (600, 1040), (450, 1100), (740, 1150), (600, 600), (420, 860), (800, 1000), (640, 1300))
big = spots(50, (500, 800), (700, 1000))

case('nothing dim', body(), none)
case('dim spots, 48 px', body(), inside)
case('large dim spots, 100 px', body(), big)
for gap in (4, 12, 40):
    case(f'{gap} px from the left edge', body(cx=380 + gap), spots(24, (60 + gap, 900), (90 + gap, 800), (90 + gap, 1000), (200, 1100), (300, 1200)))
    case(f'{gap} px from the lower edge', body(cy=H - 700 - gap), spots(24, (600, H - 60 - gap), (520, H - 90 - gap), (680, H - 90 - gap), (500, 1300), (700, 1200)))
case('cut by one edge, dim inside', body(cy=300), inside & (y > 550), mirror=(600, 350))
case('cut by one edge, dim at the edge', body(cy=300), spots(60, (600, 0)) | spots(24, (500, 700), (700, 600), (600, 800)), mirror=(600, 350))
case('cut by one edge, dim band along it', body(cy=300), (y < 60) & (abs(x - 600) < 250), mirror=(600, 350))
case('cut by four, dim inside', body(a=620, b=915), inside)
case('cut by four, dim at an edge', body(a=620, b=915), inside | spots(60, (0, 900)))


def wing(cell):
    """A leaf of veins, 5 px wide, with a body beside it; each cell clear, the dim ground's sheen in it."""
    leaf = ellipse(700, 900, 420, 760)
    rim = leaf & ~ellipse(700, 900, 412, 752)
    veins = leaf & ((x % cell < 5) | ((y + (x // cell % 2) * cell / 2) % cell < 5)) | rim
    trunk = ellipse(200, 900, 110, 600)
    return leaf | trunk, leaf & ~veins & ~trunk


for cell in (20, 34, 44, 60, 90):
    case(f'clear wing, cells of {cell} px', *wing(cell), mirror=(200, 900))
case('dark smooth animal, 3 x ground', body(), inside, skin=.0022, rough=0)
case('dark smooth animal, 2 x ground', body(), inside, skin=.0015, rough=0)
case('dark rough animal, 3 x ground', body(), inside, skin=.0022)
grey = np.array([.0022, .0026, .003], np.float32)
case('grey ground, bright animal', body(), inside, ground=grey, skin=.06)
case('grey ground, animal 1.7 x ground', body(), inside, ground=grey, skin=.0045)
case('grey ground, animal darker', body(), inside, ground=grey, skin=.0012)
