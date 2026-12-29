"""A page pulled apart: which panes lie on one sheet, where each sheet goes, and what ties them. No call lives here.

Straight, each sheet is moved by the same way from the one under it, a whole number of dots, and nothing on it changes: a
millimetre stays a millimetre. Turned, the pile is seen from far away, without perspective: a place x, y of the page on the sheet that
lies z above the lowest comes to
    X = x cos(turn) + z sin(turn),   Y = y cos(tilt) - x sin(turn) sin(tilt) + z cos(turn) sin(tilt).
Sheets are drawn from the lowest up. Neither turn nor tilt goes past a quarter turn, so the one that lies higher is always the nearer.
"""
import math
from typing import NamedTuple

import numpy as np

from . import faces, laid
from . import marks as mk

AIR = 1.06                                          # from a sheet to the next, straight, in widths of the page
EDGE = 8.0                                          # mm round the drawing
MOST = 80                                           # degrees: past it a sheet is a line
GROUND, FRAMES, TIES = 'the page itself', 'frames', 'threads and names'     # layers that are no pane
OWN = (GROUND, FRAMES, TIES)


class Part(NamedTuple):
    """What one pane, or the drawing round the sheets, lays down: a layer of a file."""
    name: str
    group: str | None
    marks: list


class Drawing(NamedTuple):
    size: tuple                                     # mm
    parts: list                                     # Part, the lowest first
    ways: dict                                      # {sheet: six numbers}, as marks.Sheet has them
    sheets: list                                    # [(name, [panes])], the lowest first


def sheets(stands, out):
    """The sheets of a page, the lowest first: [(name, [panes])]. A pane with no `group` is a sheet by itself."""
    shown = {m.pane for m in out}
    rows, there = [], set()
    for name, p in stands.items():
        if p.get('off') or name not in shown and not (p['kind'] == 'picture' and p['of']['of'] == 'step'):
            continue                                # a step that changed nothing has an empty sheet, and it is there
        sheet = p.get('group') or name
        if rows and rows[-1][0] == sheet:
            rows[-1][1].append(name)
            continue
        if sheet in there:
            between = next(n for s, some in reversed(rows) for n in some if s != sheet)
            raise ValueError(f'the group {sheet!r} is one sheet, and {between!r} lies between its panes. Name them one after the other, or give '
                             'them a z=')
        there.add(sheet)
        rows.append((sheet, [name]))
    return rows


def flat(view):
    apart, turn, tilt = view
    return not turn and not tilt and not np.any(apart)


def said(view, size, many):
    """How a page is pulled apart, in a sentence or two."""
    _, turn, tilt = view
    if turn or tilt:
        a, b = math.radians(turn), math.radians(tilt)
        return (f'Seen from the side, turn {turn:g} and tilt {tilt:g} degrees, its {many} sheets {_gap(view, size):.4g} mm apart: 10 mm across are drawn '
                f'{10 * math.hypot(math.cos(a), math.sin(a) * math.sin(b)):.3g} mm long, and 10 mm down {10 * math.cos(b):.3g}. A size bar is '
                'shortened with its sheet and is true along itself only. The gap between the sheets is no depth of the animal')
    x, y = _step(view, size)
    way = ' and '.join(f'{abs(v):.4g} mm {word[v < 0]}' for v, word in ((x, ('to the right', 'to the left')), (y, ('down', 'up'))) if v)
    return f'Pulled apart: each of its {many} sheets lies {way} from the one under it, and all of them have their true size'


def _gap(view, size):
    return (float(np.hypot(*view[0])) if np.ndim(view[0]) else float(view[0]) * size[0])


def _step(view, size):
    return tuple(view[0]) if np.ndim(view[0]) else (float(view[0]) * AIR * size[0], 0.0)


def ways(view, size, many, k):
    """Where each sheet goes, before the drawing has its edges: six numbers a sheet."""
    if view[1] or view[2]:
        a, b = math.radians(view[1]), math.radians(view[2])
        c, s, q, t = math.cos(a), math.sin(a), math.cos(b), math.sin(b)
        gap = _gap(view, size)
        return [(c, 0.0, i * gap * s, -s * t, q, i * gap * c * t) for i in range(many)]
    x, y = _step(view, size)
    return [(1.0, 0.0, round(i * x * k) / k, 0.0, 1.0, round(i * y * k) / k) for i in range(many)]


def go(way, x, y):
    return way[0] * x + way[1] * y + way[2], way[3] * x + way[4] * y + way[5]


def moved(m, x, y):
    """The same mark so many mm further."""
    if isinstance(m, (mk.Line, mk.Area)):
        return m._replace(points=m.points + (x, y))
    if isinstance(m, mk.Words):
        return m._replace(at=(m.at[0] + x, m.at[1] + y))
    return m._replace(box=(m.box[0] + x, m.box[1] + y, *m.box[2:]))


def pressed(page, out, stands):
    """The page laid flat, in the same parts."""
    rows = sheets(stands, out)
    return Drawing(page.size, [Part(n, stands[n].get('group'), [m for m in out if m.pane == n]) for _, panes in rows for n in panes], {}, rows)


def drawn(page, out, stands, view, k, light):
    """The page's marks as a drawing of its sheets."""
    W, H = page.size
    rows = sheets(stands, out)
    raw = ways(view, (W, H), len(rows), k)
    turned = bool(view[1] or view[2])
    large = max(1.0, H / 250)                       # a large page is looked at from further away, and its names grow with it
    ties = []
    drawer = laid.Drawer(page, TIES, None, light, k, ties, [])
    mine = page._setting('faces', None)
    corners, boxes, frames = [], [], []
    # A name stands under its sheet where the next one leaves it room, and else in a column at the right, tied to its sheet.
    across = min((abs(b[2] - a[2]) for a, b in zip(raw, raw[1:])), default=1e9)
    under, column = across >= 30 * large, max(go(way, W, y)[0] for way in raw for y in (0, H)) + 8 * large
    low = None
    for i, ((name, panes), way) in enumerate(zip(rows, raw)):
        r = .15                                     # just outside, so that a pane that fills its sheet does not cover it
        p = np.array([go(way, *q) for q in ((-r, -r), (W + r, -r), (W + r, H + r), (-r, H + r), (-r, -r))])
        frames.append(mk.Line(p, .15 * large, drawer.rgb('hair'), 1, None, FRAMES, name))
        four = [go(way, *q) for q in ((0, 0), (W, 0), (W, H), (0, H))]
        corners += four
        left = four[3][1] >= four[2][1]             # its name stands under its lower corner
        (x, y), align = four[3] if left else four[2], 'left' if left else 'right'
        wide, top = min(max(abs(four[1][0] - four[0][0]), 45 * large), across - 3 * large), y + 7 * large
        if not under:
            (x, y), align, wide = four[2], 'left', 60 * large
            top = y if low is None else max(y, low + 2 * large)
            ties.append(mk.Line(np.array([(x, y), (column - 1.5 * large, top - 1.3 * large)]), .1 * large, drawer.rgb('dim'), .8, None, TIES, f'{name} to its name'))
            x = column
        for text, size, face, colour in ((f'{i + 1}  {name}', 11 * large, 'italic', 'ink'),
                                         (_about(stands, panes, turned), 7 * large, 'narrow', 'dim')):
            text = '\n'.join(faces.folded(text, size, faces.face(face, mine), wide))
            first = len(ties)
            drawer.type(text, x, top, size, face, colour, align, key=name)
            boxes += [laid.box_round(m) for m in ties[first:] if isinstance(m, mk.Words)]
            top += (text.count('\n') + 1) * laid.LINE * size * faces.PT
        low = top
    place = {n: way for (_, panes), way in zip(rows, raw) for n in panes}
    ties[:0] = [mk.Line(np.array([go(place[a], *p), go(place[b], *q)]), .1 * large, drawer.rgb('dim'), .8, (1.2 * large, 1.2 * large), TIES,
                        f'{a} to {b}') for a, p, b, q in tied(page, out, stands, place) if place[a] != place[b]]
    corners += [p for b in boxes for p in ((b[0], b[1]), (b[2], b[3]))]
    lo, hi = np.min(corners, 0), np.max(corners, 0)
    ox, oy = (math.ceil((EDGE * large - v) * k) / k for v in lo)
    size = tuple(math.ceil((v + o + EDGE * large) * k) / k for v, o in zip(hi, (ox, oy)))
    place = {n: (*w[:2], w[2] + ox, *w[3:5], w[5] + oy) for n, w in place.items()}
    by_pane = {}
    for m in out:
        by_pane.setdefault(m.pane, []).append(m)
    parts = [Part(FRAMES, None, [moved(m, ox, oy) for m in frames])]
    for name, panes in rows:
        for n in panes:
            way, its = place[n], by_pane.get(n, [])
            parts.append(Part(n, stands[n].get('group'), [mk.Sheet(its, way, (W, H), n, '')] if turned and its else
                              [moved(m, way[2], way[5]) for m in its]))
    parts.append(Part(TIES, None, [moved(m, ox, oy) for m in ties]))
    return Drawing(size, parts, {name: place[panes[0]] for name, panes in rows}, rows)


def tied(page, out, stands, there):
    """What belongs together: (a pane, its place, the pane that it belongs to, the place there), in mm of the flat page."""
    figures = [n for n in there if stands[n]['kind'] == 'picture' and not stands[n].get('size')]
    for name in there:
        p = stands[name]
        on = p.get('on')
        if p['kind'] == 'words' and p.get('at') and on in there:
            end = page._place(stands[on]).mm(*p['at'])
            yield name, end, on, end
        elif p['kind'] == 'pen' and on in there:
            q = [(*m.points.min(0), *m.points.max(0)) if isinstance(m, (mk.Line, mk.Area)) else laid.box_round(m) if isinstance(m, mk.Words) else
                 (m.box[0], m.box[1], m.box[0] + m.box[2], m.box[1] + m.box[3]) for m in out if m.pane == name]
            if q:
                x0, y0 = np.min(q, 0)[:2]
                x1, y1 = np.max(q, 0)[2:]
                for corner in ((float(x0), float(y0)), (float(x1), float(y1))):
                    yield name, corner, on, corner
        elif p['kind'] == 'picture' and p.get('size') and p['of']['of'] != 'step':
            here = page._place(p)
            host = next((n for n in figures if _same(p['of'], stands[n]['of'], here, page._place(stands[n]))), None)
            if host:
                on = page._place(stands[host])
                x, y, w, h = here.box
                for corner in ((x, y), (x + w, y + h)):
                    yield name, corner, host, on.mm(*np.subtract(here._back(*corner), .5))


def _same(a, b, p, q):
    """Whether two panes show places of one master, so that a place of the one is a place of the other."""
    known = lambda of, s: of['of'] in ('photograph', 'step') or s.sure or bool(s.frame)
    return a == b or known(a, p.source) and known(b, q.source)


def _about(stands, panes, turned=False):
    """What a sheet holds, in a few words for the line under its name."""
    if len(panes) == 1:
        return what(stands[panes[0]]) + (', shortened with its sheet and true along itself only' if turned and stands[panes[0]]['kind'] == 'bar' else '')
    froms = list(dict.fromkeys(s for n in panes for s in sources(stands[n])))
    bars = [n for n in panes if stands[n]['kind'] == 'bar'] if turned else []
    return ', '.join(panes) + (f'. {"; ".join(froms)}' if froms else '') + (f'. {bars[0]} is shortened with its sheet and true along itself only' if bars else '')


def what(p):
    """What a pane is, in words that tell no file and no photograph."""
    kind, on = p['kind'], f' on {p["on"]!r}' if p.get('on') else ''
    if kind == 'picture':
        of = p['of']
        if of['of'] == 'step':
            shows = {'did': 'amber: brighter, blue: darker', 'mask': 'white: where it changed anything'}.get(p.get('shows'), '')
            number = ('steps ' if len(of['ns']) > 1 else 'step ') + ', '.join(map(str, of['ns'])) if of['ns'] else ''
            return ', '.join(w for w in (number, of.get('by') and f'by {of["by"]}', of.get('says'), shows) if w)
        return f'a detail, {p["size"]:g} pixels wide' if p.get('size') else 'a picture'
    froms = '; '.join(sources(p))
    word = {'words': 'words', 'pen': 'a drawing', 'bar': 'a size bar', 'sources': 'where the words come from'}[kind]
    return word + on + (f', {froms}' if froms else '')


def sources(p):
    """Where the words of a pane come from: seen, open, record: which, given: by whom."""
    return list(dict.fromkeys(str(s) for _, _, s, _ in laid.worded({'': p}) if s))
