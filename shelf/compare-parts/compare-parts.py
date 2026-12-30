"""How one picture differs from another of the same subject, part by part: lighter or darker, purer or paler, and where a hard new edge lies.

    got = compare_parts(light, other)    # two pictures of one framing and one size. What it tells is how `other` differs
    got['parts']                         # the parts that moved most, each with its place, its stops of light and its colour
    got['edges'], got['new edges']       # how many hard edges `other` has that `light` has not, and where: a repair that shows

From tone_only.py of the black jewel beetle, which compared two gradings of it. The edges are from the lanes that mended a beetle by hand: a
line of 8 px or more along which two neighbours were moved by amounts that lie over 10 of 255 apart. For versions of one photograph,
look(S, versions) shows them, and price(a, b) of the bench tells a whole merge from another.
"""
import cv2
import numpy as np

ROWS, COLUMNS = ('top', 'upper middle', 'lower middle', 'bottom'), ('left', 'middle left', 'middle right', 'right')


def _codes(light):
    v = np.clip(light, 0, 1)
    return np.where(v <= .0031308, v * 12.92, 1.055 * np.maximum(v, 1e-9) ** (1 / 2.4) - .055).astype(np.float32) * 255


def _edges(d, least, long):
    """Places where the difference itself has a step: flat on both sides, and all of it between two neighbours."""
    found = np.zeros(d.shape[:2], np.uint8)
    for c in range(d.shape[2]):
        for turn in (0, 1):
            v = d[..., c].T if turn else d[..., c]
            v = cv2.blur(v, (1, 5), borderType=cv2.BORDER_REFLECT)                          # along the edge
            m = cv2.blur(v, (3, 1), borderType=cv2.BORDER_REFLECT)
            step, wide = np.zeros_like(v), np.zeros_like(v)
            step[:, 1:] = np.abs(v[:, 1:] - v[:, :-1])
            wide[:, 2:-2] = np.abs(m[:, 3:-1] - m[:, :-4])                                  # three px on one side, three on the other
            hit = ((wide > least) & (step > .6 * wide)).astype(np.uint8)
            found |= hit.T if turn else hit
    n, which, about, mid = cv2.connectedComponentsWithStats(found, connectivity=8)
    good = [k for k in range(1, n) if max(about[k, 2], about[k, 3]) >= long]
    return np.isin(which, good), [(int(mid[k][0]), int(mid[k][1]), int(max(about[k, 2], about[k, 3]))) for k in good]


def compare_parts(light, other, least=10., long=8, tell=6):
    """`least`: from how many of 255 codes on a step counts as a new edge, `long`: over how many px. `tell`: how many parts are named."""
    a, b = (np.nan_to_num(np.asarray(v, np.float32)) for v in (light, other))
    if a.shape != b.shape:
        raise ValueError(f'two pictures of one size and one framing are compared, and these are {a.shape[1::-1]} and {b.shape[1::-1]}')
    top = max(float(np.percentile(a[::2, ::2], 99.5)), 1e-6)
    a, b = a / top, b / top
    h, w = a.shape[:2]
    (na, nb), rows = (np.maximum(v.mean(-1), 0) for v in (a, b)), []
    pure = lambda v: float((1 - v.min() / max(v.max(), 1e-6)))
    for i in range(4):
        for j in range(4):
            box = np.s_[i * h // 4:(i + 1) * h // 4, j * w // 4:(j + 1) * w // 4]
            lit = (na[box] > .002) & (nb[box] > .002)
            if lit.mean() < .1:
                continue
            x, y = np.log2(na[box][lit] / .18), np.log2(nb[box][lit] / na[box][lit])
            for name, low, high in (('dark', 0, 33), ('middle', 33, 67), ('light', 67, 100)):
                part = (x >= np.percentile(x, low)) & (x <= np.percentile(x, high))
                stops = float(np.median(y[part]))
                colour = pure(b[box][lit][part].mean(0)) - pure(a[box][lit][part].mean(0))
                rows.append((abs(stops) + 2 * abs(colour), f'{ROWS[i]} {COLUMNS[j]}, its {name} third', round(stops, 2), round(colour, 3)))
    rows.sort(key=lambda r: -r[0])
    parts = [f"{where}: {abs(s):.2f} stops {'lighter' if s > 0 else 'darker'}" + (f", {'purer' if c > 0 else 'paler'} by {abs(c):.2f}" if abs(c) >= .03 else '')
             for size, where, s, c in rows[:tell] if size >= .05]
    edges, places = _edges(_codes(b) - _codes(a), least, long)
    same = not parts and not places
    return {'parts': parts, 'edges': len(places), 'new edges': places[:20], 'stops there and here': np.clip(np.log2((nb + .002) / (na + .002)), -2, 2),
            'edges map': edges.astype(np.float32)} | ({'nothing': 'the two do not differ in any part'} if same else {})


SIZE = 400


def _made(seed=2):
    rng = np.random.default_rng(seed)
    grain = np.exp(cv2.GaussianBlur(rng.normal(size=(SIZE, SIZE)), (0, 0), 1.2) * .5).astype(np.float32)
    return np.float32([.2, .24, .12]) * grain[..., None]


def small():
    """A quarter that is a quarter, a half and one stop lighter is named with its stops, a hard square is a new edge, a soft one is none."""
    light, q = _made(), SIZE // 4
    for stops in (.25, .5, 1.):
        other = light.copy()
        other[q:2 * q, 2 * q:3 * q] *= 2 ** stops
        said = compare_parts(light, other)['parts']
        assert said and all(p.startswith('upper middle middle right') for p in said), said
        assert all(abs(float(p.split(': ')[1].split()[0]) - stops) < .1 and 'lighter' in p for p in said), said
    square = np.zeros((SIZE, SIZE), np.float32)
    square[150:190, 210:250] = 1
    shown = _codes(light / np.percentile(light[::2, ::2], 99.5))
    back = lambda c: np.where(c / 255 <= .04045, c / 255 / 12.92, ((np.maximum(c, 0) / 255 + .055) / 1.055) ** 2.4)
    top = np.percentile(light[::2, ::2], 99.5)
    dim = np.minimum(shown, 200)                                    # room for 25 codes more
    for soft, many in ((0, True), (8, False)):
        m = cv2.blur(square, (soft, soft)) if soft else square
        got = compare_parts((back(dim) * top).astype(np.float32), (back(dim + 25 * m[..., None]) * top).astype(np.float32))
        assert (got['edges'] > 0) == many, (soft, got['edges'], got['new edges'])
    same = compare_parts(light, light.copy())
    assert same['parts'] == [] and same['edges'] == 0 and 'nothing' in same


def harm():
    """Two pictures that are only shifted by two pixels read as full of new edges, though nothing was mended."""
    rng = np.random.default_rng(5)
    light = cv2.resize(rng.uniform(.05, .8, (20, 20)).astype(np.float32), (SIZE, SIZE), interpolation=cv2.INTER_NEAREST)[..., None] * np.ones(3, np.float32)
    assert compare_parts(light, np.roll(light, 2, 1))['edges'] > 5
