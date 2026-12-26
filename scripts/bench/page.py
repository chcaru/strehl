"""The page that a telephone opens: one file, with pictures in one frame and an answer to copy. No call lives here.

A page leaves the house, and nothing sent out comes back. So three doors stand in front of it: `check_file` lets only finished
pictures in, by what a file holds and not by its name; `check_words` reads every word that goes on it; `proof` reads the page
as it would leave, before it is written. Pictures go in as pixels packed anew: nothing that a file carried beside its pixels
comes along.
"""
import base64
import html
import json
import pathlib
import re
import unicodedata

import cv2
import numpy as np

from . import closed, loosen
from . import photograph as ph

HERE = pathlib.Path(__file__).with_name('page.html')
WHOLE_Q, PART_Q = 86, 90                        # of the small copy, and of the places at true pixels
LONGEST = 4096                                  # some telephones draw nothing larger than 16 million pixels
SHARE = 0.45                                    # of the room goes to the small copies, the rest to the places
MORE = [
    ('a number as long as a date or a serial number', r'(?<![\d.])\d{7,}(?!\d)'),
    ('a position', r"""\d{1,3}\s*°|\b\d{1,3}\.\d{4,}\s*°?\s*[,NSEW]"""),
    ('an address', r"""\b(?:https?|ftp|file)://\S*|\bwww\.\S+"""),
]


# ---- the doors ---------------------------------------------------------------------------------------

def check_file(path):
    """Refuse a file that is no finished picture, whatever it is called: a capture, a master, a program."""
    path = pathlib.Path(path)
    with open(path, 'rb') as f:
        head = f.read(16)
    no = 'It does not go on a page, and nothing was written'
    if head[:3] == b'\xff\xd8\xff' or head[:8] == b'\x89PNG\r\n\x1a\n':
        return
    if head[:2] in (b'MZ', b'\x7fE') or head[:4] in (b'\xcf\xfa\xed\xfe', b'\xca\xfe\xba\xbe', b'PK\x03\x04') or head[:2] == b'#!':
        raise ValueError(f'{path.name} is a program or a packed folder, whatever its name says. {no}.')
    if head[:4] not in (b'II*\0', b'MM\0*', b'II+\0', b'MM\0+'):
        raise ValueError(f'{path.name} is not a finished picture (TIFF, PNG or JPEG). {no}.')
    import tifffile
    try:
        with tifffile.TiffFile(path) as t:
            raw = 'DNGVersion' in t.pages[0].tags or t.pages[0].tags.get(330) or t.pages[0].is_reduced
            pages = [t.pages[0], *(q for q in (t.pages[0].pages or []))] if raw else [t.pages[0]]
            raw = raw or any(int(q.photometric) in (32803, 34892) or int(q.compression) in (32767, 34713, 65000) for q in pages)
            first = t.pages[0]
            shape, kind = first.shape, first.dtype
    except (tifffile.TiffFileError, ValueError, IndexError, AttributeError, TypeError) as why:
        raise ValueError(f'{path.name} is not a TIFF that can be read ({type(why).__name__}). {no}.') from None
    if raw:
        raise ValueError(f'{path.name} is a capture: what a camera wrote, whatever its name says. {no}. Develop it, and offer that.')
    if kind not in (np.uint8, np.uint16) or len(shape) != 3 or shape[-1] not in (3, 4):
        raise ValueError(f'{path.name} holds {kind} {shape}: a master or a measurement, not a finished picture. {no}. Develop it, '
                         'and offer that.')


# In the words of a question these are refused too. A page's own script has such things in it, so `proof` does not ask for them.
IN_WORDS = [
    ('a day', loosen.DATE),
    ('a position', r"""(?i)\b\d{1,3}(?:\.\d+)?\s*(?:deg(?:rees?)?\b\.?|°)[\s\d.'"]*(?:min(?:utes?)?\b\.?)?[\s\d.'"]*(?:sec(?:onds?)?\b\.?)?\s*"""
                   r"""(?:north|south|east|west|[nsew])\b"""),
    ('an address', r"""(?i)\b[\w-]+(?:\.[\w-]+)*\.(?:com|org|net|edu|gov|info|io|app|dev|eu|uk|us|de|fr|ch|at|it|es|nl)\b(?:/\S*)?"""),
    ('an address', r"""(?i)\b[a-z][a-z\d+.-]{1,9}://\S+|\b[\w-]{2,}\.[a-z]{2,6}/\w\S*|\b\d{1,3}(?:\.\d{1,3}){3}\b"""),
    ('a path', r"""(?<![:\w/])//[\w.-]+/[\w$.-]\S*|%\w+%[\\/]\S*|\$(?:\w+|\{\w+\}|env:\w+)[\\/]\S*"""),
    ('a path', r"""\b[A-Za-z]\s*:\s*\\\S*|[\w.~$-]+\\[\w.$-]+\S*|(?<![\w/])~(?:[A-Za-z][\w-]*)?/\w\S*"""),
    ('a path', r"""(?<![\w:/.<])/(?:etc|home|root|Users|mnt|media|var|tmp|opt|srv|Volumes)/\S*"""),
    ("a machine's own number", r"""(?i)(?<![\w:-])[\da-f]{2}(?:[:-][\da-f]{2}){5}(?![\w:-])"""),
    ('a telephone number', r"""\+\d[\d\s().-]{7,}\d"""),
]


def _bare(text):
    """A text as a reader sees it: wide letters made narrow, and signs without a width taken out, that would part a path or a day."""
    return ''.join(c for c in unicodedata.normalize('NFKC', str(text)) if unicodedata.category(c) != 'Cf')


def _serial(text):
    """Words that hold letters or hyphens, and so many figures that they may be a number of a thing."""
    return [('a number that may be a serial number', w) for w in re.findall(r'[A-Za-z\d]+(?:[-_/][A-Za-z\d]+)*', text)
            if sum(c.isdigit() for c in w) >= (5 if re.search('[A-Za-z]', w) else 7)]


def told(text, S=None):
    """What a text would tell a stranger: [(what, the words)]."""
    text = str(text)
    got = [(('an ' if what[0] in 'aeiou' else 'a ') + what, w) for what, w in loosen.private(text, places=False)]
    got += [(what, m.group(0)) for what, p in MORE for m in re.finditer(p, text)]
    for part in _folders(S) if S is not None else ():
        got += [('the name of a folder', m.group(0)) for m in re.finditer(re.escape(part), text, re.I)]
    return got


def _folders(S):
    """Names of the photograph's own folders that a stranger could learn something from: those with figures in them."""
    entry = S.entry
    paths = [entry.get('path'), entry.get('map'), *entry.get('renders', []), S.folder]
    parts = {p for path in paths if path for p in pathlib.PurePath(str(path)).parts}
    return {p for p in parts if len(p) > 4 and re.search(r'\d', p) and p != S.name}


def check_words(S, **words):
    """Refuse words that tell a path, a folder, a day, a serial number, a position in figures, an address, or a name that
    private.txt holds. A person's name or a place in words is not known here."""
    for where, text in words.items():
        bare = _bare(text)
        more = [(what, m.group(0)) for what, p in IN_WORDS for m in re.finditer(p, bare)] + _serial(bare)
        for what, found in [*told(text, S), *told(bare, S), *more][:1]:
            raise ValueError(f'{where.replace("_", " ")} holds {what}, "{found}", and a page leaves the house. Nothing was '
                             'written: say it in other words')


def proof(page, S=None):
    """Read a page as it would leave. ValueError names what must not go."""
    rest, at = [], 0
    for m in re.finditer(r'data:image/jpeg;base64,([A-Za-z0-9+/=]+)', page):
        rest.append(page[at:m.start()])
        at = m.end()
        data = base64.b64decode(m[1])
        kinds = _parts(data)
        if kinds - {0xDB, 0xC0, 0xC2, 0xC4, 0xDA, 0xDD, 0xE0}:
            raise ValueError('a picture on the page carries more than its pixels')
    rest = '\n'.join([*rest, page[at:]])
    if re.search(r'data:(?!["\s;,])[\w/+-]+', rest.replace("img-src data:", '')):
        raise ValueError('the page holds a file that is not one of its pictures')
    for what, found in told(rest, S)[:1]:
        raise ValueError(f'the page holds {what}, "{found}"')
    if re.search(r'<(?:link|iframe|object|embed|form|base)\b|\bimport\s*\(|\bfetch\s*\(|XMLHttpRequest|WebSocket|sendBeacon|@import|url\(',
                 rest):
        raise ValueError('the page would reach outside itself')


def _parts(data):
    """The kinds of the segments of a JPEG before its pixels; 0 where it is none, or has something behind its end."""
    if data[:2] != b'\xff\xd8' or data[-2:] != b'\xff\xd9':
        return {0}
    at, kinds = 2, set()
    while at < len(data) - 4 and data[at] == 0xFF:
        kind = data[at + 1]
        kinds.add(kind)
        if kind == 0xDA:
            return kinds
        at += 2 + int.from_bytes(data[at + 2:at + 4], 'big')
    return kinds | {0}


# ---- the pictures ------------------------------------------------------------------------------------

def pixels(p):
    """A picture under the frame, sRGB, 8 bits, [y, x, red green blue]."""
    from .develop import Finished, _image
    a = p.whole() if isinstance(p, Finished) else _image(p.finished()[0])
    out = np.empty(a.shape, np.uint8)
    for i in range(0, len(a), 512):
        out[i:i + 512] = (a[i:i + 512].astype(np.uint32) + 128) // 257
    return out


def _jpeg(a, quality, fine=False):
    how = [cv2.IMWRITE_JPEG_QUALITY, quality, cv2.IMWRITE_JPEG_OPTIMIZE, 1, cv2.IMWRITE_JPEG_SAMPLING_FACTOR,
           cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444 if fine else cv2.IMWRITE_JPEG_SAMPLING_FACTOR_420]
    return cv2.imencode('.jpg', a[..., ::-1], how)[1].tobytes()


def _where(sides, size, places, many):
    """The middles of the places that go along at true pixels: those that were named, or where the versions differ most."""
    if places:
        return places[:4]
    step = max(1, round(max(size) / 800))
    small = [cv2.resize(a, (size[0] // step, size[1] // step), interpolation=cv2.INTER_AREA).astype(np.int16) for a in sides]
    if len(small) > 1:
        apart = np.max([np.abs(b - small[0]).sum(-1) for b in small[1:]], 0).astype(np.float32)
    else:
        g = small[0].sum(-1).astype(np.float32)
        apart = np.abs(g - cv2.GaussianBlur(g, (0, 0), 3))
    n = max(3, round(max(apart.shape) / 7))
    apart, out = cv2.blur(apart, (n, n)), []
    for _ in range(many):
        i, j = np.unravel_index(int(apart.argmax()), apart.shape)
        if apart[i, j] <= 0:
            break
        out.append(((j + .5) * step, (i + .5) * step))
        apart[max(i - n, 0):i + n, max(j - n, 0):j + n] = 0
    return out


def _cuts(places, size, n):
    """Squares of n pixels round the places, inside the picture."""
    w, h = size
    out = []
    for x, y in places:
        a, b = min(n, w), min(n, h)
        cut = (int(min(max(x - a / 2, 0), w - a)), int(min(max(y - b / 2, 0), h - b)), a, b)
        if cut not in out:
            out.append(cut)
    return out


def packed(sides, room, places=None):
    """All versions packed alike into `room` bytes: ([[whole, place, ...] of each side], places [x, y, w, h], how many times
    smaller the whole ones are, and by how many codes of 255 a dot at a place is off, 99 in 100)."""
    size = sides[0].shape[1], sides[0].shape[0]
    room = room * 3 / 4 / len(sides)                                    # a page holds them as signs, four for three

    def whole(edge):
        k = min(1, edge / max(size))
        small = sides if k == 1 else [cv2.resize(a, (round(size[0] * k), round(size[1] * k)), interpolation=cv2.INTER_AREA)
                                      for a in sides]
        return [_jpeg(a, PART_Q if k == 1 else WHOLE_Q, k == 1) for a in small], size[0] / small[0].shape[1]
    if max(size) <= LONGEST:
        all_of_it, shrink = whole(max(size))
        if max(map(len, all_of_it)) <= room:
            return [[a] for a in all_of_it], [], 1.0, _loss(sides, all_of_it)
    for edge in (LONGEST, 3400, 2800, 2400, 2000, 1700, 1400, 1100, 900, 600, 400, 200):
        if edge > max(size):
            continue
        wholes, shrink = whole(edge)
        if max(map(len, wholes)) <= SHARE * room:
            break
    else:
        raise ValueError('there is no room on the page for this many versions. Give it more, mb=, or fewer versions')
    room -= max(map(len, wholes))
    middles = _where(sides, size, places, 3)
    for n in (1800, 1500, 1250, 1050, 900, 750, 600, 480, 360, 240):
        cuts = _cuts(middles, size, n)
        parts = [[_jpeg(a[y:y + h, x:x + w], PART_Q, True) for x, y, w, h in cuts] for a in sides]
        if max(sum(map(len, p)) for p in parts) <= room:
            loss = max(_loss([a[y:y + h, x:x + w]], [p[i]]) for a, p in zip(sides, parts) for i, (x, y, w, h) in enumerate(cuts)) \
                if cuts else 0
            return [[a, *p] for a, p in zip(wholes, parts)], [list(c) for c in cuts], shrink, loss
    return [[a] for a in wholes], [], shrink, 0


def _loss(sides, jpegs):
    worst = 0
    for a, j in zip(sides, jpegs):
        b = cv2.imdecode(np.frombuffer(j, np.uint8), cv2.IMREAD_COLOR)[..., ::-1]
        worst = max(worst, int(np.ceil(np.percentile(np.abs(a.astype(np.int16) - b), 99))))
    return worst


# ---- the page ----------------------------------------------------------------------------------------

def make(S, note, sides, *, places=None, mb=6):
    """The text of a page. `note` is the file of the question; `sides` is [(letter, name or None, pixels)]."""
    kind, letters = note.get('kind', 'offer'), [q for q, _, _ in sides]
    size = (sides[0][2].shape[1], sides[0][2].shape[0]) if sides else (1, 1)
    room = mb * 1e6 - len(HERE.read_bytes()) - 4000
    pictures, parts, shrink, loss = packed([a for _, _, a in sides], room, places) if sides else ([], [], 1.0, 0)
    paint = note.get('paint')
    data = {'kind': kind, 'number': note['number'], 'mark': note['mark'], 'question': note['question'], 'size': size,
            'sides': [{'letter': q, 'name': name} for q, name, _ in sides], 'parts': parts, 'shrink': round(shrink, 3),
            'at': [[round(v, 1) for v in p] for p in places or []], 'paint': 'over' if paint is True else paint or None}
    how = ('Answer in the chat, in your own words.' if kind == 'ask' else
           f'Answer in the chat with one word: {", ".join(letters[:-1])} or {letters[-1]}. Or none.')
    if sides and parts:
        how += (f' The whole ones are {shrink:.1f} times smaller than the picture. Enlarge the places below them: they hold true '
                f'pixels, off by at most {loss} of 255 in 99 dots of 100.')
    elif sides:
        how += f' These are true pixels, off by at most {loss} of 255 in 99 dots of 100.'
    figures = []
    for (letter, name, _), jpegs in zip(sides, pictures):
        said = html.escape(f'{letter}, {name}' if name else letter)
        images = ''.join(f'<img data-l="{letter}" data-n="{n}" alt="{said}" src="data:image/jpeg;base64,'
                         f'{base64.b64encode(j).decode()}">' for n, j in enumerate(jpegs))
        figures.append(f'<figure>{images}<figcaption>{said}</figcaption></figure>')
    text = HERE.read_text(encoding='utf-8')
    fill = {'TITLE': 'A question' if kind == 'offer' else 'A request', 'QUESTION': html.escape(note['question']), 'HOW': html.escape(how),
            'FIGURES': '\n'.join(figures), 'DATA': json.dumps(data).replace('<', '\\u003c')}
    page = re.sub(r'\{\{([A-Z]+)\}\}', lambda m: fill[m[1]], text)
    proof(page, S)
    if len(page.encode()) > mb * 1e6:
        raise ValueError(f'the page would be {len(page) / 1e6:.1f} MB, more than mb={mb}')
    return page


def label(p):
    """What a page calls a picture beside its letter. A file's name is no label: it may tell a day or an animal."""
    from .develop import Finished
    return p.name if not isinstance(p, Finished) or getattr(p, 'labelled', False) else None


def place_for(out):
    """The path of a new page. It is never written over, nor beside a master."""
    out = pathlib.Path(out).resolve()
    if out.suffix.lower() not in ('.html', '.htm'):
        raise ValueError(f"a page is an .html file, not {out.suffix!r}: out='page.html'")
    if not out.parent.is_dir():
        raise FileNotFoundError(f'{out.parent} is not there: name a folder that is')
    if out.exists():
        raise FileExistsError(f'{out} is there already. Take a new name')
    closed.refuse(out)
    if any(p.suffix.lower() in ('.tif', '.tiff') and ph.is_master(p) for p in out.parent.iterdir()):
        raise ValueError(f'{out.parent} holds a master. Nothing is written beside a master; name a folder of your own')
    return out
