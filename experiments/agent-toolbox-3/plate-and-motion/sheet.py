"""A sheet: views, marks and type on one page measured in millimetres.

One display list, two outputs: a 16-bit raster in linear light (then coded for Display P3), and a PDF whose
type and rules are outlines and whose pictures are the raster's own pixels. Black is code 0 wherever nothing
is drawn. Probe code; needs numpy, cv2, tifffile, fontTools, uharfbuzz.
"""
import zlib

import cv2
import numpy as np
import tifffile
import uharfbuzz as hb
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from PIL import ImageCms

FONTS = 'C:/strehl-scratch/impl/tb3-plate-and-motion/fonts/'
PT = 25.4 / 72
_faces = {}


def decode(v):
    v = np.asarray(v, np.float32)
    return np.where(v <= .04045, v / 12.92, ((np.maximum(v, 0) + .055) / 1.055) ** 2.4)


def encode(v):
    v = np.clip(np.asarray(v, np.float32), 0, 1)
    return np.where(v <= .0031308, v * 12.92, 1.055 * v ** (1 / 2.4) - .055)


def face(name, wght=None):
    key = (name, wght)
    if key not in _faces:
        f = TTFont(FONTS + name)
        if wght and 'fvar' in f:
            f = instantiateVariableFont(f, {'wght': wght}, inplace=False)
        import io
        b = io.BytesIO()
        f.save(b)
        blob = hb.Blob(b.getvalue())
        _faces[key] = (f, f.getGlyphSet(), hb.Font(hb.Face(blob)), f['head'].unitsPerEm, f.getGlyphOrder())
    return _faces[key]


def flatten(value, k, dx, dy):
    """Contours of a recorded glyph in mm, y down; curves cut into short lines, kept as curves for the PDF."""
    out, cur, ops = [], [], []
    at = (0, 0)
    P = lambda p: (dx + p[0] * k, dy - p[1] * k)
    for op, a in value:
        if op == 'moveTo':
            cur = [P(a[0])]
            at = a[0]
            ops.append(('m', P(a[0])))
        elif op == 'lineTo':
            cur.append(P(a[0]))
            at = a[0]
            ops.append(('l', P(a[0])))
        elif op == 'qCurveTo':
            pts = list(a)
            on = [((pts[i][0] + pts[i + 1][0]) / 2, (pts[i][1] + pts[i + 1][1]) / 2) for i in range(len(pts) - 2)]
            on.append(pts[-1])
            for c, e in zip(pts[:-1], on):
                for t in np.linspace(0, 1, 9)[1:]:
                    cur.append(P(((1 - t) ** 2 * at[0] + 2 * t * (1 - t) * c[0] + t * t * e[0],
                                  (1 - t) ** 2 * at[1] + 2 * t * (1 - t) * c[1] + t * t * e[1])))
                c1 = (at[0] + 2 / 3 * (c[0] - at[0]), at[1] + 2 / 3 * (c[1] - at[1]))
                c2 = (e[0] + 2 / 3 * (c[0] - e[0]), e[1] + 2 / 3 * (c[1] - e[1]))
                ops.append(('c', P(c1), P(c2), P(e)))
                at = e
        elif op == 'curveTo':
            c1, c2, e = a
            for t in np.linspace(0, 1, 13)[1:]:
                u = 1 - t
                cur.append(P(tuple(u ** 3 * at[i] + 3 * u * u * t * c1[i] + 3 * u * t * t * c2[i] + t ** 3 * e[i]
                                   for i in (0, 1))))
            ops.append(('c', P(c1), P(c2), P(e)))
            at = e
        elif op in ('closePath', 'endPath'):
            if len(cur) > 2:
                out.append(np.array(cur))
            cur = []
            ops.append(('h',))
    return out, ops


class Sheet:
    def __init__(self, w, h, ppi, ground=(0, 0, 0)):
        self.w, self.h, self.ppi = w, h, ppi
        self.k = ppi / 25.4
        self.size = (round(w * self.k), round(h * self.k))
        self.px = np.empty((self.size[1], self.size[0], 3), np.float32)
        self.px[:] = decode(ground)
        self.ops = []
        self.report = []

    # Views ---------------------------------------------------------------------------------------------
    def view(self, src, box, frame, turn=0., um=None, name='', key=None):
        """`src` (linear RGB) seen through `frame` = centre x, y and width in source px, into `box` mm."""
        x, y, w, h = box
        X0, Y0 = round(x * self.k), round(y * self.k)
        W, H = round((x + w) * self.k) - X0, round((y + h) * self.k) - Y0
        s = frame[2] / W                                     # source px an output px
        cx, cy = frame[:2]
        c, sn = np.cos(np.radians(turn)) * s, np.sin(np.radians(turn)) * s
        M = np.array([[c, -sn, cx - c * W / 2 + sn * H / 2 + (c - sn) / 2 - .5],
                      [sn, c, cy - sn * W / 2 - c * H / 2 + (c + sn) / 2 - .5]])
        # Only the part of the source that is read.
        r = np.hypot(W, H) * s / 2 + 8 * max(s, 1)
        ax, ay = int(max(0, cx - r)), int(max(0, cy - r))
        bx, by = int(min(src.shape[1], cx + r + 1)), int(min(src.shape[0], cy + r + 1))
        part = np.array(src[ay:by, ax:bx], np.float32)
        M[:, 2] -= (ax, ay)
        if s > 1.02:                                         # one gaussian matched to the step, then cubic
            part = cv2.GaussianBlur(part, (0, 0), .42 * np.sqrt(s * s - 1))
        out = cv2.warpAffine(part, M, (W, H), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP,
                             borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        out = np.maximum(out, 0)
        if key is not None:
            out = key(out)
        self.px[Y0:Y0 + H, X0:X0 + W] = out
        v = View(self, box, frame, s, turn, um, name)
        self.report.append(v)
        return v

    # Marks ---------------------------------------------------------------------------------------------
    def shape(self, contours, colour, alpha=1., ops=None):
        """Filled contours in mm (even-odd within one call as fonts use nonzero without overlaps)."""
        contours = [np.asarray(c, float) for c in contours if len(c) > 2]
        if not contours:
            return
        a = np.concatenate(contours)
        X0, Y0 = np.floor(a.min(0) * self.k).astype(int) - 1
        X1, Y1 = np.ceil(a.max(0) * self.k).astype(int) + 2
        X0, Y0, X1, Y1 = max(X0, 0), max(Y0, 0), min(X1, self.size[0]), min(Y1, self.size[1])
        if X1 <= X0 or Y1 <= Y0:
            return
        S = 8
        m = np.zeros(((Y1 - Y0) * S, (X1 - X0) * S), np.uint8)
        poly = [np.round((c * self.k - (X0, Y0)) * S * 16 - 8).astype(np.int32) for c in contours]
        cv2.fillPoly(m, poly, 255, lineType=cv2.LINE_8, shift=4)
        cov = m.reshape(Y1 - Y0, S, X1 - X0, S).mean((1, 3), dtype=np.float32)[..., None] / 255 * alpha
        p = self.px[Y0:Y1, X0:X1]
        p += (decode(np.array(colour, np.float32)) - p) * cov
        self.ops.append((ops or [q for c in contours for q in
                                 [('m', c[0])] + [('l', v) for v in c[1:]] + [('h',)]], colour, alpha))

    def line(self, a, b, colour, mm=.1, alpha=1.):
        a, b = np.array(a, float), np.array(b, float)
        d = b - a
        n = np.array([-d[1], d[0]]) / max(np.hypot(*d), 1e-9) * mm / 2
        self.shape([[a + n, b + n, b - n, a - n]], colour, alpha)

    def poly(self, pts, colour, mm=.1, alpha=1.):
        for a, b in zip(pts[:-1], pts[1:]):
            self.line(a, b, colour, mm, alpha)

    def rule(self, box, colour, mm=.1, alpha=1.):
        x, y, w, h = box
        for a, b in (((x - mm / 2, y), (x + w + mm / 2, y)), ((x - mm / 2, y + h), (x + w + mm / 2, y + h)),
                     ((x, y), (x, y + h)), ((x + w, y), (x + w, y + h))):
            self.line(a, b, colour, mm, alpha)

    def square(self, at, colour, mm=.8, line=None):
        x, y = at
        if line:
            self.rule((x - mm / 2, y - mm / 2, mm, mm), colour, line)
        else:
            self.shape([[(x - mm / 2, y - mm / 2), (x + mm / 2, y - mm / 2), (x + mm / 2, y + mm / 2),
                         (x - mm / 2, y + mm / 2)]], colour)

    # Type ----------------------------------------------------------------------------------------------
    def type(self, at, text, font, pt, colour, align='l', track=0., wght=None, feats=None, alpha=1., draw=True):
        """One line, `at` its baseline in mm; `track` in thousandths of an em. Returns its width in mm."""
        f, glyphs, hf, upm, order = face(font, wght)
        k = pt * PT / upm
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(hf, buf, feats or {})
        w = sum(p.x_advance for p in buf.glyph_positions) * k + track / 1000 * pt * PT * (len(buf.glyph_infos) - 1)
        x = at[0] - {'l': 0, 'c': w / 2, 'r': w}[align]
        if draw:
            contours, ops = [], []
            for g, p in zip(buf.glyph_infos, buf.glyph_positions):
                pen = DecomposingRecordingPen(glyphs)
                glyphs[order[g.codepoint]].draw(pen)
                c, o = flatten(pen.value, k, x + p.x_offset * k, at[1] - p.y_offset * k)
                self._glyph(c, o, colour, alpha)
                x += p.x_advance * k + track / 1000 * pt * PT
        return w

    def _glyph(self, c, o, colour, alpha):
        self.shape(c, colour, alpha, o)

    # Out -----------------------------------------------------------------------------------------------
    def coded(self):
        out = np.empty(self.px.shape, np.uint16)
        for y in range(0, len(out), 256):
            out[y:y + 256] = np.round(encode(self.px[y:y + 256]) * 65535)
        return out

    def tiff(self, path, icc):
        tifffile.imwrite(path, self.coded(), photometric='rgb', resolution=(self.ppi, self.ppi), resolutionunit=2,
                         compression='zlib', predictor=True, iccprofile=icc, metadata=None, software='Strehl plate probe')

    def pdf(self, path, icc, pictures):
        """`pictures`: the raster as it stood before marks (16-bit codes). Type and rules stay outlines."""
        u = 72 / 25.4
        H = self.h * u
        s = [f'q {self.w * u:.3f} 0 0 {H:.3f} 0 0 cm /I Do Q /C cs']
        states, seen = [], {}
        for ops, col, alpha in self.ops:
            if alpha not in seen:
                seen[alpha] = f'G{len(seen)}'
                states.append(f'/{seen[alpha]} << /ca {alpha:.3f} >>')
            s.append(f'/{seen[alpha]} gs ' + ' '.join(f'{c:.4f}' for c in col) + ' sc')
            for o in ops:
                s.append(' '.join(f'{p[0] * u:.3f} {H - p[1] * u:.3f}' for p in o[1:]) + ' ' + o[0])
            s.append('f')
        body = zlib.compress('\n'.join(s).encode(), 9)
        im = zlib.compress(pictures.astype('>u2').tobytes(), 6)
        prof = zlib.compress(icc, 9)
        objs = [b'<< /Type /Catalog /Pages 2 0 R >>', b'<< /Type /Pages /Kids [3 0 R] /Count 1 >>',
                (f'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {self.w * u:.3f} {H:.3f}] /Contents 4 0 R /Resources '
                 f'<< /XObject << /I 5 0 R >> /ColorSpace << /C [/ICCBased 6 0 R] >> /ExtGState << {" ".join(states)} >> >> >>').encode(),
                b'<< /Length %d /Filter /FlateDecode >>\nstream\n' % len(body) + body + b'\nendstream',
                (f'<< /Type /XObject /Subtype /Image /Width {self.size[0]} /Height {self.size[1]} /BitsPerComponent 16 '
                 f'/ColorSpace [/ICCBased 6 0 R] /Filter /FlateDecode /Length {len(im)} >>\nstream\n').encode() + im + b'\nendstream',
                b'<< /N 3 /Length %d /Filter /FlateDecode >>\nstream\n' % len(prof) + prof + b'\nendstream']
        out = bytearray(b'%PDF-1.6\n%\xe2\xe3\xcf\xd3\n')
        at = []
        for i, o in enumerate(objs, 1):
            at.append(len(out))
            out += b'%d 0 obj\n' % i + o + b'\nendobj\n'
        x = len(out)
        out += b'xref\n0 %d\n0000000000 65535 f \n' % (len(objs) + 1) + b''.join(b'%010d 00000 n \n' % a for a in at)
        out += b'trailer << /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n' % (len(objs) + 1, x)
        open(path, 'wb').write(out)


class View:
    """What a view knows of itself: where each source pixel stands on the page, and its size in the world."""

    def __init__(self, sheet, box, frame, s, turn, um, name):
        self.sheet, self.box, self.frame, self.s, self.turn, self.um, self.name = sheet, box, frame, s, turn, um, name

    def at(self, x, y):
        """Page mm of a source pixel."""
        t = np.radians(self.turn)
        dx, dy = (x - self.frame[0]) / self.s, (y - self.frame[1]) / self.s
        u, v = dx * np.cos(t) + dy * np.sin(t), -dx * np.sin(t) + dy * np.cos(t)
        bx, by, bw, bh = self.box
        return np.array([bx + bw / 2 + u / self.sheet.k, by + bh / 2 + v / self.sheet.k])

    @property
    def times(self):
        """How many times life size the view is printed."""
        return 1000 / (self.um * self.s * self.sheet.k)

    def mm(self, world_mm):
        return world_mm * self.times


def p3_profile():
    d = tifffile.TiffFile('C:/strehl-scratch/impl/qf-plates/plates/glitter-weevil-plain-16bit.tif').pages[0]
    return bytes(d.tags[34675].value)
