"""The pits of the black jewel beetle's pronotum as a chart of the sky, 330 x 250 mm, drawn with the pen alone.

    python experiments/agent-toolbox-build/p5/pit-atlas.py a-new-file.png [a-folder-of-faces]

No picture lies on this page. Each star is a pit that a rule found in the chosen picture: where it lies, how large it shines there
and in which colour are the picture's. The lines follow a rule too: from a strong one to the nearest that is stronger still, where there is room between them and it is near.
Places are the master's x, y, laid flat, with no lens between. stacks.json knows `black-jewel-beetle`, as for plate-jewel.py.
"""
import importlib.util
from pathlib import Path
import sys

sys.path.insert(0, 'scripts')
import cv2
import numpy as np

from bench import compose, stack
from bench.look import _light
from bench.photograph import opened

_spec = importlib.util.spec_from_file_location('scarab', Path(__file__).with_name('plate-scarab.py'))
scarab = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(scarab)

STEP = 4                                            # the pits are looked for in a copy, 4 pixels to one
EDGE = [(2560, 1780), (2900, 1660), (3300, 1640), (3700, 1670), (4040, 1790), (4500, 2150), (5000, 2680), (5270, 3130), (5450, 3560),
        (5640, 4080), (5300, 4010), (4750, 3960), (4300, 3980), (3850, 4060), (3500, 4200), (3340, 4310), (3180, 4190), (2850, 4030),
        (2400, 3960), (1900, 3990), (1400, 4070), (950, 4140), (1130, 3600), (1400, 3000), (1700, 2570), (2050, 2130)]     # read off the picture
LEFT, TOP, EACH = 18, 40, 294 / 4900                # mm, mm, and mm for a pixel; the chart begins at x 850, y 1550
CORNER = (850, 1550)


def pits(file):
    """[(x, y, radius in pixels, light, colour)], the brightest first: spots brighter than what lies round them."""
    a = opened(file)
    x0, y0 = CORNER
    a = _light(cv2.resize(np.asarray(a[y0:4350, x0:5750]), None, fx=1 / STEP, fy=1 / STEP, interpolation=cv2.INTER_AREA))
    light = a @ np.float32([.2126, .7152, .0722])
    near = cv2.GaussianBlur(light, None, 5)
    spots = cv2.morphologyEx((near > .006 + 1.7 * cv2.GaussianBlur(light, None, 40)).astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    n, label, stats, middle = cv2.connectedComponentsWithStats(spots)
    inside = cv2.fillPoly(np.zeros(light.shape, np.uint8), [np.int32((np.array(EDGE) - CORNER) / STEP)], 1)
    inside = cv2.erode(inside, np.ones((41, 41), np.uint8))
    out = []
    for i in range(1, n):
        x, y, w, h, area = stats[i]
        cx, cy = middle[i]
        if not 60 < area < 1400 or max(w, h) > 2.6 * min(w, h) or not inside[int(cy), int(cx)]:
            continue
        its = a[y:y + h, x:x + w][label[y:y + h, x:x + w] == i]
        shine = float(np.percentile(its @ np.float32([.2126, .7152, .0722]), 90))
        hue = its.mean(0) / its.mean(0).max()
        out.append((x0 + STEP * cx, y0 + STEP * cy, STEP * (area / np.pi) ** .5, shine, tuple(float(v) for v in (.12 + .88 * hue ** .6))))
    return sorted(out, key=lambda p: -p[2] * p[3] ** .5)


def atlas(S, name='atlas', faces=None):
    found = pits(S.entry['theirs']['file'])
    mm = lambda x, y: (LEFT + (x - CORNER[0]) * EACH, TOP + (y - CORNER[1]) * EACH)
    bright = found[:70]

    def net(g):
        for x in range(1000, 5751, 500):
            g.line([mm(x, 1600), mm(x, 4350)], .07, 'hair', strength=.45, name=f'x {x}')
            g.words(f'{x:,}', (mm(x, 0)[0], TOP + 2800 * EACH + 6), size=7, face='narrow', colour='dim', align='middle', name=f'number x {x}')
        for y in range(2000, 4001, 500):
            g.line([mm(900, y), mm(5700, y)], .07, 'hair', strength=.45, name=f'y {y}')
            g.words(f'{y:,}', (LEFT - 1, mm(0, y)[1] + .9), size=7, face='narrow', colour='dim', align='right', name=f'number y {y}')

    joined = []

    def lines(g):
        for i, (x, y, *_) in enumerate(bright[1:], 1):
            j = min(range(i), key=lambda j: np.hypot(bright[j][0] - x, bright[j][1] - y))
            a, b = np.array(mm(x, y)), np.array(mm(*bright[j][:2]))
            far = np.hypot(*(b - a))
            u = (b - a) / far
            ra, rb = bright[i][2] * EACH + .7, bright[j][2] * EACH + .7
            if ra + rb < far < 40:
                g.line([a + u * ra, b - u * rb], .16, '#7fa8dc', strength=.9, name=f'from star {i + 1}')
                joined.append(i)

    def stars(g):
        turn = np.linspace(0, 2 * np.pi, 22, endpoint=False)
        for i, (x, y, r, shine, colour) in enumerate(found, 1):
            at, size = np.array(mm(x, y)), r * EACH
            g.area(at + 1.25 * size * np.stack([np.cos(turn), np.sin(turn)], 1), colour, .2, name=f'glow {i}')
            g.area(at + .5 * size * np.stack([np.cos(turn), np.sin(turn)], 1), colour, 1, name=f'star {i}')

    with compose(S, name, page=(330, 250), faces=faces) as c:
        c.pane('net', net)
        c.pane('edge', lambda g: g.line([mm(*p) for p in EDGE], .2, 'amber', closed=True, dash=(1.2, 1.4), strength=.75, name='edge'))
        c.pane('lines', lines)
        c.pane('stars', stars)
        c.pane('title', 'The sky of a black jewel beetle', box=(LEFT, 12), size=27, face='italic')
        c.pane('what', f'Each star is one of {len(found)} pits in the shield behind the beetle\'s head, drawn where it lies, in the colour in which it '
               f'shines. The {len(joined)} lines join strong ones, by size and light, to the nearest that is stronger still. A program found the pits: it '
               'leaves out the rim, misses some, and took a few bits of gloss for pits.', box=(LEFT, 25, 225), size=10, face='narrow', source='record: found in the photograph by pit-atlas.py')
        c.pane('north', 'towards the head', box=(LEFT + 126, 34), size=9, face='narrow', colour='dim')
        c.pane('foot', "The numbers along the edge count pixels of the photograph, for no scale has been measured for this animal. The dashed line is "
               "the shield's edge as an agent saw it; no person has checked it.", box=(LEFT, 226, 225), size=8, face='narrow', colour='dim')
    return c


if __name__ == '__main__':
    S = stack('black-jewel-beetle', author='plate agent')
    c = atlas(S, 'the sky of a beetle', scarab.garamond(sys.argv[2])) if len(sys.argv) > 2 else atlas(S)
    c.write(sys.argv[1])
