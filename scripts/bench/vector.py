"""A page as SVG and as PDF: lines stay lines, words stay words, and pictures lie in it without loss at 8 bits. No call lives here.

Both take the marks that the PNG is drawn from, letter by letter at the same places, so all three files show one page.
"""
import base64
import functools
import io
import math
import struct
import zlib
from xml.sax.saxutils import escape, quoteattr

import cv2
import numpy as np

from . import draw, faces
from .marks import Area, Image, Line, Sheet, Words

FACE = 'font-kerning:none;font-variant-ligatures:none;white-space:pre'


def n(v):
    """A number as short as it may be: a ten-thousandth of a millimetre is enough."""
    out = f'{float(v):.4f}'.rstrip('0').rstrip('.')
    return '0' if out in ('-0', '') else out


def flat(marks):
    """All marks, those on sheets too."""
    for m in marks:
        if isinstance(m, Sheet):
            yield from m.marks
        else:
            yield m


def _faces(marks, mine, outlines):
    """The letters that each face is asked for, and those faces whose letters go in as shapes."""
    asked = {}
    for m in flat(marks):
        if isinstance(m, Words) and m.text.strip():
            asked.setdefault(m.face, set()).update(m.text)
    return asked, {w for w in asked if outlines or not faces.face(w, mine).may}


def said(marks, mine, outlines):
    """What there is to know about the type in the file, in a sentence each."""
    asked, shapes = _faces(marks, mine, outlines)
    names = lambda ws: ', '.join(dict.fromkeys(faces.face(w, mine).family for w in ws))
    out = []
    inside = [w for w in asked if w not in shapes]
    if inside:
        out.append(f'Words can be searched. The file carries of {names(inside)} only the letters that it uses.')
    if shapes:
        why = 'as asked' if outlines else 'for their makers do not let them lie in a file'
        out.append(f'The words in {names(shapes)} are shapes, {why}: they cannot be searched or retyped.')
    return out


@functools.lru_cache(32)
def _cut(file, letters):
    """A face with nothing but these letters in it, and nothing that would move them: (TTFont, its bytes)."""
    from fontTools import subset
    from fontTools.ttLib import TTFont
    options = subset.Options(layout_features=[], notdef_outline=True, hinting=False)
    options.drop_tables += ['GSUB', 'GPOS', 'GDEF', 'kern', 'meta', 'STAT', 'BASE', 'MERG']
    t = TTFont(file, recalcTimestamp=False)
    s = subset.Subsetter(options)
    s.populate(text=letters)
    s.subset(t)
    out = io.BytesIO()
    t.save(out)
    return TTFont(io.BytesIO(out.getvalue())), out.getvalue()


def shape(w, f):
    """A line of type as shapes, in mm of the page: ('M', x, y), ('L', x, y), ('C', six numbers), ('Z',)."""
    from fontTools.pens.basePen import BasePen
    glyphs, k, out = f.font.getGlyphSet(), w.size * faces.PT / f.em, []
    c, s = math.cos(math.radians(w.turn)), math.sin(math.radians(w.turn))

    class Shapes(BasePen):
        def put(self, kind, *points):
            flat = []
            for px, py in points:
                x, y = here + px * k, -py * k
                flat += [w.at[0] + x * c - y * s, w.at[1] + x * s + y * c]
            out.append((kind, *flat))

        def _moveTo(self, p):
            self.put('M', p)

        def _lineTo(self, p):
            self.put('L', p)

        def _curveToOne(self, a, b, p):
            self.put('C', a, b, p)

        def _closePath(self):
            out.append(('Z',))

    pen = Shapes(glyphs)
    for letter, here in w.line:
        if letter > ' ':
            glyphs[f.glyph(letter) or '.notdef'].draw(pen)
    return out


def _eight(codes):
    out = np.empty(codes.shape, np.uint8)
    for i in range(0, len(codes), 512):
        out[i:i + 512] = (codes[i:i + 512].astype(np.uint32) + 128) // 257
    return out


def _png(m):
    """The dots of a picture as a PNG of 8 bits, with how much each hides where it hides less than all."""
    a = _eight(m.codes)[..., ::-1]
    if m.cover is not None:
        a = np.dstack([a, np.round(np.clip(m.cover, 0, 1) * 255).astype(np.uint8)])
    return cv2.imencode('.png', a)[1].tobytes()


def _jpeg(m):
    return cv2.imencode('.jpg', _eight(m.codes)[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 92])[1].tobytes()


def _joined(p):
    """The points of a line, and whether it comes back to where it began."""
    closed = len(p) > 2 and bool((p[0] == p[-1]).all())
    return (p[:-1] if closed else p), closed


def _each(marks):
    """Every mark with the way of the sheet that it lies on, None where it lies on the page itself."""
    for m in marks:
        if isinstance(m, Sheet):
            yield from ((one, m.way) for one in m.marks)
        else:
            yield m, None


def _of_a_sheet(marks):
    """How large the sheets of a page are that is pulled apart: what runs over the edge of one is cut there, as at the edge of a page."""
    return next((m.size for m in marks if isinstance(m, Sheet)), None)


# ---- SVG ------------------------------------------------------------------------------------------------

def called(word):
    """What a face is called inside the file."""
    return 'page-' + word.replace(' ', '-')


def svg(out, marks, size, ground, mine, name, outlines=False, hand=''):
    """The page as SVG into an open file, its units mm. A group for each pane, which carries the pane's name. `hand`, letters that
    a hand may type: then each face goes in with all of them, each mark with its name, and photographs are packed as JPEG."""
    asked, shapes = _faces(marks, mine, outlines)
    if hand:
        asked = {w: {*hand, *asked.get(w, ())} for w in {*asked, 'serif'}}
    rgb = lambda c: '#' + ''.join(f'{round(v * 255):02x}' for v in c)
    faint = lambda m, what: f' {what}="{n(m.strength)}"' if m.strength < 1 else ''
    path = lambda p, end: 'M' + 'L'.join(f'{n(x)} {n(y)}' for x, y in p) + end
    out.write(f'<svg xmlns="http://www.w3.org/2000/svg" width="{n(size[0])}mm" height="{n(size[1])}mm" '
              f'viewBox="0 0 {n(size[0])} {n(size[1])}">\n<title>{escape(name)}</title>\n<style>\n')
    for word in sorted(asked):
        if word not in shapes and faces.face(word, mine).may:
            data = _cut(faces.face(word, mine).file, ''.join(sorted(asked[word])))[1]
            out.write(f'@font-face{{font-family:"{called(word)}";src:url(data:font/ttf;base64,{base64.b64encode(data).decode()})}}\n'
                      f'.{called(word)}{{font-family:"{called(word)}";{FACE}}}\n')
    out.write(f'</style>\n<rect width="{n(size[0])}" height="{n(size[1])}" fill="{rgb(ground)}"/>\n')
    sheet = _of_a_sheet(marks)
    if sheet:
        out.write(f'<clipPath id="sheet"><rect width="{n(sheet[0])}" height="{n(sheet[1])}"/></clipPath>\n')
    now, inside = None, None
    for m, way in _each(marks):
        if way != inside:                           # a sheet seen from the side: all that lies on it goes one way
            out.write(('</g>\n' if now is not None else '') + ('</g>\n' if inside else '')
                      + (f'<g transform="matrix({" ".join(f"{way[i]:.8g}" for i in (0, 3, 1, 4, 2, 5))})" clip-path="url(#sheet)">\n' if way else ''))
            now, inside = None, way
        if m.pane != now:
            out.write(('</g>\n' if now is not None else '') + f'<g data-pane={quoteattr(m.pane)}>\n')
            now = m.pane
        its = f' data-mark={quoteattr(m.key)}' if hand else ''
        if isinstance(m, Image):
            m = draw.whole(m)
            x, y, w, h = map(n, m.box)
            kind, data = ('jpeg', _jpeg(m)) if hand and m.cover is None else ('png', _png(m))
            out.write(f'<image{its} x="{x}" y="{y}" width="{w}" height="{h}" preserveAspectRatio="none"{faint(m, "opacity")} '
                      f'href="data:image/{kind};base64,{base64.b64encode(data).decode()}"/>\n')
        elif isinstance(m, Line):
            p, closed = _joined(m.points)
            dash = f' stroke-dasharray="{" ".join(map(n, m.dash))}"' if m.dash else ''
            out.write(f'<path{its} d="{path(p, "Z" if closed else "")}" fill="none" stroke="{rgb(m.rgb)}" stroke-width="{n(m.width)}" '
                      f'stroke-linecap="round" stroke-linejoin="round"{dash}{faint(m, "stroke-opacity")}/>\n')
        elif isinstance(m, Area):
            out.write(f'<path{its} d="{path(m.points, "Z")}" fill="{rgb(m.rgb)}" fill-rule="evenodd"{faint(m, "fill-opacity")}/>\n')
        elif m.text.strip() and m.face in shapes:
            d = ''.join(c[0] + ' '.join(map(n, c[1:])) for c in shape(m, faces.face(m.face, mine)))
            out.write(f'<path{its} aria-label={quoteattr(m.text)} d="{d}" fill="{rgb(m.rgb)}"{faint(m, "fill-opacity")}/>\n')
        elif m.text.strip():
            turn = f' rotate({n(m.turn)})' if m.turn else ''
            out.write(f'<text{its} class="{called(m.face)}" transform="translate({n(m.at[0])} {n(m.at[1])}){turn}" '
                      f'font-size="{n(m.size * faces.PT)}" fill="{rgb(m.rgb)}"{faint(m, "fill-opacity")} '
                      f'text-rendering="geometricPrecision" xml:space="preserve" x="{" ".join(n(x) for _, x in m.line)}">'
                      f'{escape(m.text)}</text>\n')
    out.write(('</g>\n' if now is not None else '') + ('</g>\n' if inside else '') + '</svg>\n')


# ---- PDF ------------------------------------------------------------------------------------------------

class _Objects:
    """The numbered parts of a PDF, written as they come."""

    def __init__(self, out):
        self.out, self.at, self.many = out, {}, 0
        out.write(b'%PDF-1.7\n%\xe2\xe3\xcf\xd3\n')

    def number(self):
        self.many += 1
        return self.many

    def put(self, body, data=None, number=None):
        number = number or self.number()
        self.at[number] = self.out.tell()
        self.out.write(f'{number} 0 obj\n'.encode())
        if data is None:
            self.out.write(body.encode('latin-1'))
        else:
            self.out.write(f'<<{body}/Length {len(data)}>>\nstream\n'.encode('latin-1') + data + b'\nendstream')
        self.out.write(b'\nendobj\n')
        return number

    def end(self, root, info):
        start = self.out.tell()
        self.out.write(f'xref\n0 {self.many + 1}\n0000000000 65535 f \n'.encode())
        for i in range(1, self.many + 1):
            self.out.write(f'{self.at[i]:010d} 00000 n \n'.encode())
        self.out.write(f'trailer\n<</Size {self.many + 1}/Root {root} 0 R/Info {info} 0 R>>\nstartxref\n{start}\n%%EOF\n'.encode())


def _packed(a):
    """Dots as a PDF takes them: the inside of a PNG, which is the same packing."""
    data, at, out = cv2.imencode('.png', a if a.ndim == 2 else a[..., ::-1])[1].tobytes(), 8, []
    while at < len(data):
        long, kind = struct.unpack('>I4s', data[at:at + 8])
        if kind == b'IDAT':
            out.append(data[at + 8:at + 8 + long])
        at += long + 12
    return (f'/Type/XObject/Subtype/Image/Width {a.shape[1]}/Height {a.shape[0]}/BitsPerComponent 8/Filter/FlateDecode/DecodeParms'
            f'<</Predictor 15/Colors {1 if a.ndim == 2 else 3}/BitsPerComponent 8/Columns {a.shape[1]}>>'), b''.join(out)


def _srgb():
    """The profile that says what the numbers of a page mean; the same bytes each time."""
    from PIL import ImageCms
    a = bytearray(ImageCms.ImageCmsProfile(ImageCms.createProfile('sRGB')).tobytes())
    a[24:36] = struct.pack('>6H', 2000, 1, 1, 0, 0, 0)
    a[84:100] = bytes(16)
    return bytes(a)


def pdf(file, marks, size, ground, mine, name, outlines=False):
    """The page as a PDF of one leaf, at its size in mm, in sRGB."""
    asked, shapes = _faces(marks, mine, outlines)
    k = 72 / 25.4
    rgb = lambda c, op: ' '.join(n(v) for v in c) + f' {op}\n'
    with open(file, 'wb') as f:
        o = _Objects(f)
        light = o.put('/N 3/Alternate/DeviceRGB/Filter/FlateDecode', zlib.compress(_srgb(), 9))
        space = o.put(f'[/ICCBased {light} 0 R]')
        type_ = {w: _type(o, faces.face(w, mine), ''.join(sorted(letters)), f'F{i}')
                 for i, (w, letters) in enumerate(asked.items()) if w not in shapes}
        shades, pictures = {}, []
        page = [f'{k:.8f} 0 0 {-k:.8f} 0 {n(size[1] * k)} cm\n/CS0 cs /CS0 CS 1 J 1 j\n',
                rgb(ground, 'sc') + f'0 0 {n(size[0])} {n(size[1])} re f\n']
        sheet = _of_a_sheet(marks)
        for m, way in _each(marks):
            strength = n(m.strength)
            if way:
                page.append('q ' + ' '.join(f'{way[i]:.8f}' for i in (0, 3, 1, 4, 2, 5)) + f' cm 0 0 {n(sheet[0])} {n(sheet[1])} re W n\n')
            page.append(f'q /{shades.setdefault(strength, f"G{len(shades)}")} gs\n')
            if isinstance(m, Image):
                m, mask = draw.whole(m), ''
                if m.cover is not None:
                    head, data = _packed(np.round(np.clip(m.cover, 0, 1) * 255).astype(np.uint8))
                    mask = f'/SMask {o.put("/ColorSpace/DeviceGray" + head, data)} 0 R'
                head, data = _packed(_eight(m.codes))
                pictures.append(o.put(f'/ColorSpace {space} 0 R{mask}{head}', data))
                x, y, w, h = m.box
                page.append(f'{n(w)} 0 0 {n(-h)} {n(x)} {n(y + h)} cm /P{len(pictures) - 1} Do\n')
            elif isinstance(m, Line):
                p, closed = _joined(m.points)
                dash = f'[{" ".join(map(n, m.dash))}] 0 d ' if m.dash else ''
                page.append(rgb(m.rgb, 'SC') + f'{n(m.width)} w {dash}' + _path(p) + ('s\n' if closed else 'S\n'))
            elif isinstance(m, Area):
                page.append(rgb(m.rgb, 'sc') + _path(m.points) + 'h f*\n')
            elif m.text.strip():
                face = faces.face(m.face, mine)
                page.append(rgb(m.rgb, 'sc'))
                if m.face in shapes:
                    word = {'M': 'm', 'L': 'l', 'C': 'c', 'Z': 'h'}
                    page.append(''.join(' '.join([*map(n, c[1:]), word[c[0]]]) + '\n' for c in shape(m, face)) + 'f\n')
                else:
                    page.append(_line(m, face, *type_[m.face]))
            page.append('Q\n' + ('Q\n' if way else ''))
        inside = o.put('/Filter/FlateDecode', zlib.compress(''.join(page).encode('latin-1'), 9))
        pages = o.number()
        leaf = o.put(f'<</Type/Page/Parent {pages} 0 R/MediaBox[0 0 {n(size[0] * k)} {n(size[1] * k)}]/Contents {inside} 0 R'
                     f'/Group<</S/Transparency/CS {space} 0 R/I true>>/Resources<</ColorSpace<</CS0 {space} 0 R>>/ExtGState<<'
                     + ''.join(f'/{g}<</ca {s}/CA {s}>>' for s, g in shades.items()) + '>>/XObject<<'
                     + ''.join(f'/P{i} {p} 0 R' for i, p in enumerate(pictures)) + '>>/Font<<'
                     + ''.join(f'/{t} {number} 0 R' for t, number, _ in type_.values()) + '>>>>>>')
        o.put(f'<</Type/Pages/Kids[{leaf} 0 R]/Count 1>>', number=pages)
        root = o.put(f'<</Type/Catalog/Pages {pages} 0 R/ViewerPreferences<</DisplayDocTitle true>>>>')
        title = b'\xfe\xff' + name.encode('utf-16-be')
        o.end(root, o.put(f'<</Title<{title.hex()}>>>'))


def _path(p):
    return ' '.join(f'{n(x)} {n(y)} {"l" if i else "m"}' for i, (x, y) in enumerate(p)) + ' '


def _type(o, face, letters, name):
    """A face in the PDF, cut to its letters, with a table back to the letters so that a word can be searched and copied:
    (what the page calls it, its number, the shape of each letter)."""
    t, data = _cut(face.file, letters)
    k, cmap, metrics = 1000 / t['head'].unitsPerEm, t.getBestCmap(), t['hmtx'].metrics
    number = {c: t.getGlyphID(cmap[ord(c)]) for c in letters if ord(c) in cmap}
    tag = ''.join(chr(65 + v % 26) for v in zlib.crc32(data).to_bytes(4, 'big') + b'pg')
    called = f'/{tag}+' + ''.join(c for c in face.name if c.isascii() and c.isalnum() or c == '-')
    file = o.put(f'/Filter/FlateDecode/Length1 {len(data)}', zlib.compress(data, 9))
    head, os2, hhea = t['head'], t['OS/2'], t['hhea']
    box = ' '.join(n(v * k) for v in (head.xMin, head.yMin, head.xMax, head.yMax))
    about = o.put(f'<</Type/FontDescriptor/FontName{called}/Flags {4 | 64 * face.italic}/FontBBox[{box}]/ItalicAngle '
                  f'{n(t["post"].italicAngle)}/Ascent {n(hhea.ascent * k)}/Descent {n(hhea.descent * k)}/CapHeight '
                  f'{n((getattr(os2, "sCapHeight", 0) or hhea.ascent) * k)}/StemV {50 + os2.usWeightClass // 10}/FontFile2 {file} 0 R>>')
    wide = ' '.join(f'{g}[{n(metrics[t.getGlyphName(g)][0] * k)}]' for g in sorted({0, *number.values()}))
    cid = o.put(f'<</Type/Font/Subtype/CIDFontType2/BaseFont{called}/CIDSystemInfo<</Registry(Adobe)/Ordering(Identity)/Supplement 0>>'
                f'/FontDescriptor {about} 0 R/CIDToGIDMap/Identity/W[{wide}]>>')
    back = {}
    for c, g in number.items():
        back.setdefault(g, c)
    rows = [f'<{g:04x}> <{c.encode("utf-16-be").hex()}>\n' for g, c in sorted(back.items())]
    hundreds = [rows[i:i + 100] for i in range(0, len(rows), 100)]
    table = ''.join(f'{len(part)} beginbfchar\n{"".join(part)}endbfchar\n' for part in hundreds)
    to = o.put('/Filter/FlateDecode', zlib.compress((
        '/CIDInit /ProcSet findresource begin 12 dict begin begincmap /CIDSystemInfo <</Registry (Adobe) /Ordering (UCS) '
        '/Supplement 0>> def /CMapName /Adobe-Identity-UCS def /CMapType 2 def\n1 begincodespacerange <0000> <ffff> '
        f'endcodespacerange\n{table}endcmap CMapName currentdict /CMap defineresource pop end end').encode()))
    return name, o.put(f'<</Type/Font/Subtype/Type0/BaseFont{called}/Encoding/Identity-H/DescendantFonts[{cid} 0 R]'
                       f'/ToUnicode {to} 0 R>>'), number


def _line(m, face, name, _, number):
    """One line of type: each letter at the place that `faces.run` gave it."""
    size = m.size * faces.PT
    c, s = math.cos(math.radians(m.turn)), math.sin(math.radians(m.turn))
    row, end = [], 0.0
    for letter, x in m.line:
        if abs(x - end) > 1e-6:
            row.append(f' {n((end - x) / size * 1000)} ')
        row.append(f'<{number.get(letter, 0):04x}>')
        end = x + face.wide(letter) * size
    return (f'BT /{name} {n(size)} Tf {c:.8f} {s:.8f} {s:.8f} {-c:.8f} {n(m.at[0])} {n(m.at[1])} Tm [{"".join(row)}] TJ ET\n')
