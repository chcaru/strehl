"""Cover a named fault of a finished picture, under a mask, and prove that nothing else changed."""
import json
import pathlib
import shutil

import cv2
import numpy as np
import tifffile

from . import closed
from . import photograph as ph
from .crumbs import Crumb
from .help import call
from .outline import disc, g

ROUND, FAR = 12, 150                                # px round a fault that a patch must match; how far it may come from
BLACK = 2                                           # of 255: what counts as cut ground


@call
def cover(what, faults, *, out, why, kind=None, source=None):
    """Covers named faults of a finished picture, and proves that nothing else changed.

    When: There is a crumb on the black, or on the wing case. It must go, and I must be able to say what was covered.
    Changes: nothing of the picture that you give. It writes a new one, and beside it <name>.covers.json, which says for each cover
        where it lies, why, and where its skin came from, and <name>.covers.png, the mask of them all. Never over an old file, beside a master,
        into a capture, or into what Strehl's desktop keeps. It never asks: it covers what you name, and marks it.
    Group: Beside the calls
    Asked as: cover, hide, take a crumb off, take dust off, patch, patch over, heal, clone, spot removal, remove, clean,
        blemish, scratch, fluff, lint, thread, a hair lying across, get rid of, prove nothing else changed
    Arguments:
        what (the path of a finished picture): a TIFF or a PNG, as develop or a finish wrote it.
        faults (a list): each a crumb from crumbs(...), a circle (x, y, radius), or a mask [y, x] at the picture's size.
        out (a path): the new file, of the same kind as the old one.
        why (words): what the fault is. It stands in the record.
        kind ('ground' or 'skin'): 'ground' cuts to black, 'skin' takes a patch from beside the fault. Without it a fault
            that has only black round it is ground, and any other is skin.
        source (dx, dy in px): where the patch comes from, counted from the fault. Without it the best match within 150 px.
    Example:
        import tempfile
        S, to = stack('made'), tempfile.mkdtemp()
        from bench.detail import picture, save_png       # develop(S, out=...) writes the true one
        whole = save_png(picture(S.light, 2), to + '/whole.png')
        c = cover(whole, [(300, 640, 6)], out=to + '/clean.png', why='a crumb on the shell')
        c
    Gives: a covering: .file, .record, .mask, .covers, a list of dicts, .changed, how many pixels differ, all inside the mask, and
        .ground, how many pixels of the ground were lit before and are now. look(before, c.file, at=(x, y)) shows both.
    Costs: seconds, and the memory of the picture twice.
    Cannot: know what lay under a fault: a patch is skin from another place, so its mark is 'drawn', and 'cut to black' on the ground.
        It cannot mend an edge, a long scratch over a pattern, or half a missing leg: look at each cover at full size.
        A master is refused: cover what you show, not what was measured. It gives no layer that can be switched off.
    Near: crumbs, outline, develop, look
    """
    return Covering(what, faults, out, why, kind, source)


class Covering:
    """A picture with covers. `file`, the new picture; `record`, what lies beside it; `mask`, [y, x], 1 where a cover may have changed
    it; `covers`, one dict each, with x, y, box, kind, mark, source and why; `changed`, how many pixels differ; `ground`, a dict of
    how many pixels outside the animal's light were lit `before` and `after`, as each cover on the ground sees it."""

    _called = 'covering'

    def __init__(self, what, faults, out, why, kind, source):
        path, out = pathlib.Path(what), pathlib.Path(out)
        if isinstance(what, ph.Stack) or path.is_file() and path.suffix.lower() in ('.tif', '.tiff') and ph.is_master(path):
            raise ValueError('a cover belongs on the finished picture, and not into the master: develop(S, out=...) writes one')
        if not path.is_file():
            raise FileNotFoundError(f'{path} is no file')
        tiff = path.suffix.lower() in ('.tif', '.tiff')
        if not tiff and path.suffix.lower() != '.png':
            raise ValueError(f'{path.name}: a TIFF or a PNG can be covered. A JPEG would change everywhere when it is written again')
        if out.suffix.lower() not in (('.tif', '.tiff') if tiff else ('.png',)):
            raise ValueError(f'the new file is of the same kind as the old one, {path.suffix}, not {out.suffix or "without an ending"}')
        if not str(why).strip():
            raise ValueError('say what the fault is: why="a crumb"')
        if kind not in (None, 'ground', 'skin'):
            raise ValueError(f"kind is 'ground' or 'skin', not {kind!r}")
        closed.refuse(out)
        if out.exists():
            raise FileExistsError(f'{out} is there already. Name a new file')
        before = self._read(path, tiff)
        if before.dtype not in (np.uint8, np.uint16) or before.ndim != 3:
            raise ValueError(f'{path.name} holds {before.dtype} {before.shape}. Three colours in 8 or 16 bits can be covered')
        a = np.array(before)
        H, W = a.shape[:2]
        faults = faults if isinstance(faults, list) else [faults]
        if not faults:
            raise ValueError('no fault was named')
        masks = [self._mask(f, W, H) for f in faults]
        all_ = np.zeros((H, W), np.uint8)
        for (x, y, w, h), m in masks:
            all_[y:y + h, x:x + w] |= (m > 0).astype(np.uint8)
        self.covers = [self._lay(a, box, m, all_, kind, source, why) for box, m in masks]
        self.mask, self.file = all_, str(out)
        self.record, stem = str(out.with_name(out.stem + '.covers.json')), out.stem
        lit = [int(sum(c[k] for c in self.covers if c['kind'] == 'ground')) for k in ('lit before', 'lit after')]
        self.ground = dict(before=lit[0], after=lit[1])
        with closed.new(out) as part:
            part = pathlib.Path(part)
            self._write(path, part, a, tiff)
            again = self._read(part, tiff)
            other = np.any(np.asarray(again) != np.asarray(before), 2)
            self.changed, stray = int(other.sum()), int((other & (all_ == 0)).sum())
            del again
            if stray:
                raise RuntimeError(f'{stray} pixels outside the mask came out changed, so nothing was written')
            for c in self.covers:
                x, y, w, h = c['box']
                c['px changed'] = int(other[y:y + h, x:x + w].sum())
            cv2.imencode('.png', all_ * 255)[1].tofile(part.with_name(stem + '.covers.png'))
            note = path.with_name(path.stem + '.covers.json')
            part.with_name(stem + '.covers.json').write_text(json.dumps({
                'from': path.name, 'from_sha256': ph.fingerprint(path), 'covers': self.covers, 'px changed': self.changed,
                'px changed outside the mask': stray, 'ground': self.ground, 'mask': stem + '.covers.png',
                'covered before': ph.read(note, {}).get('covered before', []) + ph.read(note, {}).get('covers', [])}, indent=1), 'utf-8')

    @staticmethod
    def _read(path, tiff):
        if tiff:
            return ph.opened(path)
        a = cv2.imdecode(np.fromfile(path, np.uint8), cv2.IMREAD_UNCHANGED)
        if a is None:
            raise ValueError(f'{path.name} is no picture that can be read here')
        return a

    @staticmethod
    def _write(old, new, a, tiff):
        if not tiff:
            cv2.imencode('.png', a)[1].tofile(new)
            return
        shutil.copyfile(old, new)                   # what the file says of itself stays, to the byte
        try:
            m = tifffile.memmap(new, mode='r+')
            m[...] = a
            m.flush()
            del m
        except ValueError:                          # it is packed, so it is written afresh
            with tifffile.TiffFile(old) as t:
                tags = t.pages[0].tags
                icc, words = (tags[k].value if k in tags else None for k in (34675, 'ImageDescription'))
            tifffile.imwrite(new, a, photometric='rgb', iccprofile=icc, description=words, metadata=None, rowsperstrip=64)

    @staticmethod
    def _mask(f, W, H):
        """A fault as a box and a soft mask in it, from 0 to 1."""
        if isinstance(f, Crumb):
            if f._size != (W, H):
                raise ValueError(f'the crumb was found on a picture of {f._size[0]} x {f._size[1]}, and this one is {W} x {H}')
            (x, y, w, h), on, grow = f.box, f.mask, 4
        elif isinstance(f, np.ndarray) and f.ndim == 2:
            if f.shape != (H, W):
                raise ValueError(f'a mask of {f.shape[1]} x {f.shape[0]} does not fit a picture of {W} x {H}')
            on = (f > (.5 if f.dtype.kind == 'f' or f.max() <= 1 else 127)).astype(np.uint8)
            x, y, w, h = cv2.boundingRect(on)
            on, grow = on[y:y + h, x:x + w], 2
        elif np.ndim(f) == 1 and len(f) == 3:
            cx, cy, r = (float(v) for v in f)
            if r < 1 or not (0 <= cx < W and 0 <= cy < H):
                raise ValueError(f'a circle is (x, y, radius) inside {W} x {H}, not {tuple(f)}')
            n = int(np.ceil(r))
            x, y, w, h, grow = int(round(cx)) - n, int(round(cy)) - n, 2 * n + 1, 2 * n + 1, 1
            yy, xx = np.mgrid[-n:n + 1, -n:n + 1]
            on = (yy ** 2 + xx ** 2 <= r * r).astype(np.uint8)
        else:
            raise TypeError(f'a fault is a crumb, a circle (x, y, radius) or a mask, not {type(f).__name__}. Give several as a list')
        if not on.any():
            raise ValueError('a mask is empty: it covers nothing')
        p = grow + 3
        m = g(cv2.dilate(np.pad(on, p), disc(grow)).astype(np.float32), .8)
        m = np.where(m < 1 / 64, 0, np.minimum(m * 1.05, 1)).astype(np.float32)
        x0, y0 = x - p, y - p
        l, t = max(-x0, 0), max(-y0, 0)
        m = m[t:H - y0, l:W - x0]
        return (x0 + l, y0 + t, m.shape[1], m.shape[0]), m

    def _lay(self, a, box, m, all_, kind, source, why):
        H, W = a.shape[:2]
        x, y, w, h = box
        top = np.iinfo(a.dtype).max
        r = ROUND
        x0, y0, x1, y1 = max(x - r, 0), max(y - r, 0), min(x + w + r, W), min(y + h + r, H)
        near = np.s_[y0:y1, x0:x1]
        hole = np.zeros((y1 - y0, x1 - x0), np.float32)
        hole[y - y0:y - y0 + h, x - x0:x - x0 + w] = m
        rim = (cv2.dilate((hole > 0).astype(np.uint8), disc(r)) > 0) & (all_[near] == 0)
        v = a[near].astype(np.float32) / top
        dark = v.max(2) <= BLACK / 255
        if kind is None:
            kind = 'ground' if not rim.any() or dark[rim].mean() > .98 else 'skin'
        cy, cx = (int(q) for q in np.unravel_index(m.argmax(), m.shape))
        if m.max() > .99:
            ys, xs = np.nonzero(m > .99)
            j = np.argmin((ys - ys.mean()) ** 2 + (xs - xs.mean()) ** 2)
            cy, cx = int(ys[j]), int(xs[j])
        said = {'x': x + cx, 'y': y + cy, 'box': [x, y, w, h], 'kind': kind, 'why': str(why), 'px': int((m > 0).sum()),
                'lit before': int((v.max(2) > 0)[hole > 0].sum())}
        if kind == 'ground':
            fill = np.zeros_like(v)
            soft = (hole > 0).astype(np.float32)     # black goes to the mask's rim: a ground that is cut has no half light
            said |= {'mark': 'cut to black', 'source': None}
        else:
            fill, at = self._patch(a, near, hole, rim, all_, source, top)
            soft = hole
            said |= {'mark': 'drawn', 'source': [int(q) for q in at]}
        new = v * (1 - soft[..., None]) + fill * soft[..., None]
        new = np.where((v.max(2) == 0)[..., None], 0, new)              # ground that was black stays black
        codes = np.where((hole > 0)[..., None], np.round(np.clip(new, 0, 1) * top), a[near]).astype(a.dtype)
        a[near] = codes
        said['lit after'] = int((codes.max(2) > 0)[hole > 0].sum())
        return said

    @staticmethod
    def _patch(a, near, hole, rim, all_, source, top):
        """Skin from beside the fault that looks most like what lies round it, its own light led over into the place's."""
        H, W = a.shape[:2]
        (y0, y1), (x0, x1) = ((s.start, s.stop) for s in near)
        h, w = y1 - y0, x1 - x0
        if not rim.any():
            raise ValueError('nothing clean lies round this fault, so nothing can be matched to it')
        if source is not None:
            dx, dy = (int(q) for q in source)
            if y0 + dy < 0 or x0 + dx < 0 or y1 + dy > H or x1 + dx > W:
                raise ValueError(f'source={dx, dy} leads out of the picture')
        else:
            far = max(FAR, 2 * max(h, w))
            Y, X = max(y0 - far, 0), max(x0 - far, 0)
            field = np.s_[Y:min(y1 + far, H), X:min(x1 + far, W)]
            f = np.sqrt(a[field].astype(np.float32) / top)
            t = np.sqrt(a[near].astype(np.float32) / top)
            cost = cv2.matchTemplate(f, t, cv2.TM_SQDIFF, mask=np.repeat(rim[..., None], 3, 2).astype(np.float32)) / rim.sum()
            own = cv2.matchTemplate(all_[field].astype(np.float32), (hole > 0).astype(np.float32), cv2.TM_CCORR)
            away = np.hypot(*np.mgrid[Y - y0:Y - y0 + cost.shape[0], X - x0:X - x0 + cost.shape[1]])
            cost = np.where((own > .5) | ~np.isfinite(cost), np.inf, cost + 1e-6 * away)
            if not np.isfinite(cost).any():
                raise ValueError('no clean place beside this fault is large enough. Name one with source=(dx, dy)')
            j = np.unravel_index(cost.argmin(), cost.shape)
            dy, dx = int(j[0] + Y - y0), int(j[1] + X - x0)
        got = a[y0 + dy:y1 + dy, x0 + dx:x1 + dx].astype(np.float32) / top
        here = a[near].astype(np.float32) / top
        # What the rim here is lighter than the rim there is led inwards, softly.
        on, step = (here - got) * rim[..., None], np.zeros_like(got)
        left = np.ones((h, w), np.float32)
        for s in (2, 5, 12, 30):
            d = g(rim.astype(np.float32), s)
            t = left * np.clip(d / .15, 0, 1)
            step += g(on, s) / np.maximum(d, 1e-5)[..., None] * t[..., None]
            left -= t
        return np.clip(got + step, 0, 1), (dx, dy)

    def __repr__(self):
        n = len(self.covers)
        text = [f'{n} cover{"s" * (n != 1)} in {pathlib.Path(self.file).name}: {self.changed} px differ, all inside the mask, and none outside it']
        for c in self.covers[:20]:
            src = f', skin from ({c["source"][0]:+d}, {c["source"][1]:+d})' if c['source'] else ''
            text.append(f'  {c["kind"]:6} at ({c["x"]}, {c["y"]}), {c["px"]} px, {c["mark"]}{src}: {c["why"]}')
        if n > 20:
            text.append(f'  and {n - 20} more in .covers')
        if any(c['kind'] == 'ground' for c in self.covers):
            text.append(f'  lit px on the ground under them: {self.ground["before"]} before, {self.ground["after"]} now')
        return '\n'.join(text + [f'the record: {self.record}'])
