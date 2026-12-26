"""A page that a person changes with a mouse: one file to open from disk, and the few lines that come back. No call lives here.

`write` puts the page, and what a hand may touch on it, into by-hand.html. `parse` reads the text that its button copies.
"""
import html
import io
import json
import pathlib
import re

import numpy as np

from . import faces, laid, vector
from . import marks as mk
from . import photograph as ph

HERE = pathlib.Path(__file__).with_name('by-hand.html')
LATIN = ''.join(chr(c) for r in ((0x20, 0x7F), (0xA0, 0x180), (0x2010, 0x2027), (0x2030, 0x2034), (0x2190, 0x2194)) for c in range(*r)) + '€♂♀×'


def write(page, file, dpi):
    """The page as a file for a browser, its pictures at `dpi`."""
    marks, _ = page._lay(dpi / 25.4)
    mine, light = page._setting('faces', None), sum(mk.rgb(page._setting('colour', 'black'))) > 1.5
    picture = io.StringIO()
    ground = mk.rgb(page._setting('colour', 'black'))
    vector.svg(picture, marks, page.size, ground, mine, page.name, hand=LATIN)
    text = lambda name: '#' + ''.join(f'{round(v * 255):02x}' for v in mk.rgb(name, light))
    things = list(_things(page, marks, mine, light))
    data = {'name': page.name, 'size': page.size, 'ink': text('ink'), 'amber': text('amber'), 'things': things,
            'ground': '#' + ''.join(f'{round(v * 255):02x}' for v in ground), 'taken': list(page._read()['panes'])}
    data['key'] = ph.digest(page.S.name, data)[:12]
    fill = {'TITLE': html.escape(page.name), 'NAME': html.escape(page.name), 'PAGE': picture.getvalue(),
            'DATA': json.dumps(data, ensure_ascii=False).replace('<', '\\u003c')}
    file.write_text(re.sub(r'\{\{(\w+)\}\}', lambda m: fill[m[1]], HERE.read_text('utf-8')), 'utf-8', newline='\n')
    return len(things)


def _things(page, marks, mine, light):
    """What a hand may take hold of: each with its state in mm, and with the way from mm back to the numbers that the page's file
    keeps."""
    stands = page._stand(page._read())
    rgb = lambda c: '#' + ''.join(f'{round(v * 255):02x}' for v in mk.rgb(c, light))
    beside = laid.beside(page, page._stand(page._read(), hand=False))
    shown = {m.pane for m in marks}
    for name, p in stands.items():
        if p.get('off') or name not in shown or p['kind'] == 'picture':
            continue
        place = page._place(stands[p['on']]) if p.get('on') else None
        back = place and place.affine()
        if p['kind'] in ('bar', 'sources'):
            own = [m for m in marks if m.pane == name]
            boxes = np.array([laid.box_round(m) if isinstance(m, mk.Words) else (*m.points.min(0), *m.points.max(0)) for m in own])
            x, y, *rest = p.get('box') or laid.under(place)
            yield {'pane': name, 'kind': 'block', 'said': {'bar': 'the size bar', 'sources': 'the list of sources'}[p['kind']], 'rest': rest,
                   'box': [*map(float, boxes[:, :2].min(0)), *map(float, boxes[:, 2:].max(0))], 'state': {'x': x, 'y': y}}
        elif p['kind'] == 'words':
            w = laid.begins(page, p, beside.get(name), place)
            wide = [faces.run(t, w.size, faces.face(w.face, mine))[1] for t in w.text.split('\n')]
            x, align = (w.x - max(wide), 'left') if w.align == 'right' and not p.get('box') else (w.x, w.align)
            yield {'pane': name, 'kind': 'words', 'size': w.size, 'face': vector.called(w.face), 'rgb': rgb(p.get('colour', 'ink')),
                   'align': align, 'turn': p.get('turn', 0), 'strength': p.get('strength', 1), 'back': back, 'rest': (p.get('box') or [])[2:],
                   'fold': [*(p.get('box') or [])[2:3], None][0],
                   'state': {'text': p['text'], 'x': x, 'y': w.y - .72 * w.size * faces.PT, 'off': False, 'ring': p.get('source') == 'seen',
                             'open': p.get('source') == 'open', 'end': list(place.mm(*p['at'])) if place and p.get('at') else None}}
        else:
            for key, m in p['marks'].items():
                if m.get('off') or m['mark'] not in ('line', 'area', 'words') or 'mask' in m or 'values' in m:
                    continue
                mm = lambda q: [list(place.mm(*v)) if place else list(v) for v in q]
                it = {'pane': name, 'mark': key, 'kind': m['mark'], 'back': back, 'rgb': rgb(m['colour']),
                      'strength': m.get('strength', 1) * p.get('strength', 1)}
                if m['mark'] == 'words':
                    x, y = mm([m['at']])[0]
                    yield it | {'size': m['size'], 'face': vector.called(m['face']), 'align': m['align'], 'turn': m['turn'], 'state': {
                        'text': m['text'], 'x': x, 'y': y - .72 * m['size'] * faces.PT, 'off': False, 'end': None, 'ring': m['source'] == 'seen',
                        'open': m['source'] == 'open'}}
                else:
                    yield it | {'width': m.get('width'), 'closed': m.get('closed'), 'dash': m.get('dash') and ' '.join(map(str, m['dash'])),
                                'state': {'points': mm(m['points']), 'off': False}}


# ---- what comes back -----------------------------------------------------------------------------------

LOOSE = str.maketrans({'“': '"', '”': '"', '„': '"', '\u00a0': ' '})


def parse(text, name):
    """The lines that the button copies, as [(pane, mark, what, value)]. All of them, or an error that names the line: half of
    somebody's changes is worse than none."""
    rows = [re.sub(r'^\s*(?:>\s?)*', '', row).strip() for row in str(text).replace('\r', '').split('\n')]
    begin = [i for i, row in enumerate(rows) if row.startswith('strehl page ')]
    if not begin:
        raise ValueError("these are not the lines that a page's button copies: the first one begins 'strehl page 1'")
    if len(begin) > 1:
        raise ValueError('two texts were pasted, one after the other. Give each to c.read by itself, in the order in which they were made')
    rows = [row for row in rows[begin[0]:] if row]
    head = re.fullmatch(r'strehl page (\d+) (.*)', rows[0].translate(LOOSE))
    if not head or head[1] != '1':
        raise ValueError(f'{rows[0]!r}: this bench reads the first form of such a text')
    if _word(head[2])[0] != name:
        raise ValueError(f'these changes belong to the page {_word(head[2])[0]!r}, and this one is {name!r}')
    end = next((i for i, row in enumerate(rows) if re.fullmatch(r'end \d+', row)), None)
    if end is None or int(rows[end][4:]) != end - 1:
        raise ValueError('the text was cut off or added to on the way: ' + (
            'its last line, "end" and a number, is missing' if end is None else f'it says {rows[end][4:]} changes and holds {end - 1}')
            + '. Nothing was laid in: copy it once more')
    return [_row(row) for row in rows[1:end]]


def _word(row):
    """A word in quotes at the beginning of a row, and what follows it."""
    for r in (row, row.translate(LOOSE)):           # a chat may have made its quotes round
        try:
            word, at = json.JSONDecoder().raw_decode(r)
            if isinstance(word, str):
                return word, r[at:].strip()
        except ValueError:
            continue
    raise ValueError(f'this line was changed on the way, and nothing was laid in: {row}')


def _row(row):
    bad = ValueError(f'this line was changed on the way, and nothing was laid in: {row}')
    pane, rest = _word(row)
    mark = None
    if rest.startswith('mark '):
        mark, rest = _word(rest[5:].strip())
    what, _, rest = rest.partition(' ')
    try:
        if what == 'off' and not rest:
            return pane, mark, 'off', True
        if what == 'text':
            word, left = _word(rest)
            if left:
                raise bad
            return pane, mark, 'text', word
        if what == 'new':
            x, y, word = rest.split(' ', 2)
            return pane, mark, 'new', (float(x), float(y), _word(word)[0])
        v = [float(n) for n in rest.split()]
        if what == 'points' and len(v) >= 4 and len(v) % 2 == 0:
            return pane, mark, what, [v[i:i + 2] for i in range(0, len(v), 2)]
        if what == 'at' and len(v) == 2 or what == 'box' and 2 <= len(v) <= 4:
            return pane, mark, what, v
    except ValueError:
        pass
    raise bad
