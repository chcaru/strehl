"""A file with layers, as Photoshop's published layout has it (.psd, and .psb for large ones): written and read. No call lives here.

Written from Adobe's text on the layout alone, with numpy, in the plainest form that it allows wherever readers may differ:
- every layer blends as `norm`, has no mask, no effect, no clipping, and is as opaque as its own dots say;
- dots are packed as runs of bytes (PackBits), the oldest packing there, at 8 bits and at 16;
- of 8 bits the layers stand in the layer section itself; of 16 they stand under the key `Lr16`, where the layout puts them;
- a name stands twice, as old readers want it (31 bytes) and whole, in Unicode;
- the flat picture stands behind the layers, for a program that reads no layers.
What is read may come from another program: runs of bytes, bare bytes, and both kinds of zip are taken, at 8 and 16 bits.
"""
import io
import struct
import zlib
from typing import NamedTuple

import numpy as np

LIMIT = 30000                                       # dots a side of a .psd; a .psb has ten times as many
OPEN, SHUT, END = 1, 2, 3                           # a folder's own record, and the one that closes it from below
LONG = {b'LMsk', b'Lr16', b'Lr32', b'Layr', b'Mt16', b'Mt32', b'Mtrn', b'Alph', b'FMsk', b'lnk2', b'FEid', b'FXid', b'PxSD'}

# What a program may write into the record of a layer beside its dots, and what each does to what is seen, in words.
CHANGES = {**dict.fromkeys((b'lrFX', b'lfx2', b'lmfx', b'lfxs'), 'it has effects'),
           **dict.fromkeys((b'vmsk', b'vsms'), 'it has a mask of lines'),
           **dict.fromkeys((b'SoCo', b'GdFl', b'PtFl'), 'it is filled with a colour or a pattern by the program that shows it'),
           **dict.fromkeys((b'brit', b'levl', b'curv', b'expA', b'vibA', b'hue ', b'hue2', b'blnc', b'blwh', b'phfl', b'mixr', b'clrL', b'nvrt', b'post',
                            b'thrs', b'grdm', b'selc', b'CgEd'), 'it changes the light of what lies under it')}
# And what changes nothing that is seen in a layer without effects and masks: names and numbers of layers, locks, marks in a list, dates.
SILENT = {b'luni', b'lnsr', b'lyid', b'lyvr', b'clbl', b'infx', b'tsly', b'lmgm', b'vmgm', b'lspf', b'lclr', b'fxrp', b'shmd', b'lsct', b'lsdk', b'cinf'}


class Layer(NamedTuple):
    """A layer to be written: `dots`, a function that gives its left and top dot and [h, w, red green blue cover] of 8 or 16 bits; or a
    folder, with None."""
    name: str
    dots: object = None
    folder: int = 0                                 # OPEN: the folder of this name ends here, above all that lies in it. END: it begins


# ---- packing ---------------------------------------------------------------------------------------------

def packed(row):
    """One row of bytes as runs: a count and the bytes, or a count below zero and the byte that is repeated."""
    n = len(row)
    if not n:
        return b''
    ends = np.append(np.flatnonzero(row[1:] != row[:-1]) + 1, n)
    long = np.diff(ends, prepend=0)
    out, at = bytearray(), 0                        # `at`: from here on nothing is written yet
    raw = row.tobytes()

    def bare(a, b):
        for i in range(a, b, 128):
            some = raw[i:min(b, i + 128)]
            out.append(len(some) - 1)
            out.extend(some)
    for i in np.flatnonzero(long >= 3):
        end, many = int(ends[i]), int(long[i])
        bare(at, end - many)
        for left in range(many, 0, -128):
            some = min(left, 128)
            out.extend((257 - some if some > 1 else 0, raw[end - 1]))
        at = end
    bare(at, n)
    return bytes(out)


def unpacked(data, n):
    """A row of n bytes from its runs."""
    out, at = bytearray(), 0
    while len(out) < n:
        if at >= len(data):
            raise ValueError('a row of dots ends too early')
        c = data[at]
        if c < 128:
            out += data[at + 1:at + 2 + c]
            at += 2 + c
        elif c > 128:
            out += data[at + 1:at + 2] * (257 - c)
            at += 2
        else:
            at += 1
    if len(out) != n:
        raise ValueError('a row of dots is longer than its layer')
    return bytes(out)


def _plane(a, big):
    """One colour of a layer, packed: how (1), the length of every row, the rows."""
    a = a.astype('>u2') if a.dtype == np.uint16 else a
    rows = [packed(np.frombuffer(row.tobytes(), np.uint8)) for row in a]
    return b'\0\1' + np.array([len(r) for r in rows], '>u4' if big else '>u2').tobytes() + b''.join(rows)


# ---- writing -----------------------------------------------------------------------------------------------

def _pad(data, to=4):
    return data + bytes(-len(data) % to)


def _block(key, data):
    return b'8BIM' + key + struct.pack('>I', len(data)) + data


def _resource(number, data):
    return b'8BIM' + struct.pack('>H', number) + b'\0\0' + struct.pack('>I', len(data)) + _pad(data, 2)


def write(file, flat, layers, *, dots, icc, xmp, spare, big=False):
    """The file. `flat`, [h, w, 3] of 8 or 16 bits, is the picture of all of it; `layers`, the lowest first; `dots`, how many a mm; `icc` and
    `xmp`, bytes; `spare`, an open empty file for the packed layers, which are longer than the memory may be."""
    H, W = flat.shape[:2]
    bits = flat.dtype.itemsize * 8
    if max(H, W) > LIMIT * (10 if big else 1):
        raise ValueError(f'{W} x {H} dots: a .psd ends at {LIMIT} a side' + ('' if big else '. A .psb takes ten times as many')
                         + ', and dpi= says how many there are')
    wide = '>Q' if big else '>I'
    records = []
    for layer in layers:
        name = layer.name
        # An old reader's name is of old letters; the whole one stands beside it.
        old = name.encode('ascii', 'replace')[:31]
        extra = _pad(bytes([len(old)]) + old)
        text = name.encode('utf-16-be')
        extra += _block(b'luni', _pad(struct.pack('>I', len(text) // 2) + text))
        if layer.folder:
            extra += _block(b'lsct', struct.pack('>I', layer.folder) + b'8BIMnorm')
        x, y, a = (0, 0, np.zeros((0, 0, 4), flat.dtype)) if layer.dots is None else layer.dots()
        h, w = a.shape[:2]
        lengths = []
        for c in (3, 0, 1, 2):
            # An even number of bytes, the odd one counted in its length: some readers go by the length, and some step on to the next even byte.
            data = _pad(_plane(a[..., c], big), 2) if h and w else b'\0\0'
            spare.write(data)
            lengths.append(len(data))
        del a
        records.append(struct.pack('>4iH', y, x, y + h, x + w, 4)
                       + b''.join(struct.pack('>h' + wide[1:], c, n) for c, n in zip((-1, 0, 1, 2), lengths))
                       + b'8BIMnorm' + bytes((255, 0, 8 | (16 if layer.folder else 0), 0))
                       + struct.pack('>III', len(extra) + 8, 0, 0) + extra)
    head = struct.pack('>h', len(records)) + b''.join(records)
    inside = len(head) + spare.tell()
    fill = -inside % 4
    if inside > 2 ** 31 and not big:
        raise ValueError(f'the layers take {inside / 1e9:.1f} GB, and a .psd ends at 2. Write a .psb, or fewer dots, dpi=')
    size = 8 if big else 4
    if bits == 8:
        around = struct.pack(wide, inside + fill), struct.pack('>I', 0)
    else:
        around = struct.pack(wide, 0) + struct.pack('>I', 0) + b'8BIMLr16' + struct.pack(wide, inside + fill), b''
    xmp = xmp() if callable(xmp) else xmp
    resolution = struct.pack('>IHHIHH', round(dots * 25.4 * 65536), 1, 2, round(dots * 25.4 * 65536), 1, 2)
    resources = b''.join(_resource(n, d) for n, d in ((1005, resolution), (1039, icc), (1060, xmp), (
        1057, struct.pack('>IB', 1, 1) + b''.join(struct.pack('>I', len(t)) + t.encode('utf-16-be') for t in ('Strehl',) * 2) + struct.pack('>I', 1))))
    with open(file, 'wb') as out:
        out.write(b'8BPS' + struct.pack('>H6xHIIHH', 2 if big else 1, 3, H, W, bits, 3) + struct.pack('>I', 0)
                  + struct.pack('>I', len(resources)) + resources)
        out.write(struct.pack(wide, sum(map(len, around)) + inside + fill))
        out.write(around[0] + head)
        spare.seek(0)
        while some := spare.read(1 << 22):
            out.write(some)
        out.write(bytes(fill) + around[1])
        out.write(b'\0\0')                          # the flat picture, bare: every program reads that
        for c in range(3):
            for y in range(0, H, 256):
                part = flat[y:y + 256, :, c]
                out.write((part.astype('>u2') if bits == 16 else part).tobytes())


# ---- reading -----------------------------------------------------------------------------------------------

class _Reader:
    """Bytes of an open file, one after the other; one that is not there is an error in words."""

    def __init__(self, file, end):
        self.file, self.end = file, end

    def tell(self):
        return self.file.tell()

    def take(self, n):
        if n < 0 or self.file.tell() + n > self.end:
            raise ValueError('it is cut short, or a length in it is wrong')
        return self.file.read(n)

    def skip(self, n):
        if n < 0 or self.file.tell() + n > self.end:
            raise ValueError('it is cut short, or a length in it is wrong')
        self.file.seek(n, 1)

    def get(self, form):
        got = struct.unpack('>' + form, self.take(struct.calcsize('>' + form)))
        return got if len(got) > 1 else got[0]


class Found:
    """A layer as it lies in a file: `name`; `group`, the folders round it, the outermost first; `x`, `y`, `w`, `h`; `hidden`; `opacity`,
    0 to 1; `odd`, what this reader does not draw, in words; `dots()`."""

    def __init__(self, file, rect, channels, name, flags, opacity, blend, bits, big, odd, folder):
        (self.y, self.x, bottom, right), self.name = rect, name
        self.w, self.h = right - self.x, bottom - self.y
        self.file, self.channels, self.bits, self.big, self.folder = file, channels, bits, big, folder
        self.hidden, self.opacity, self.group = bool(flags & 2), opacity / 255, ()
        self.odd = odd + ([f'it blends as {blend.decode("ascii", "replace").strip()!r}'] if blend not in (b'norm', b'pass') else [])

    def dots(self):
        """[h, w, red green blue cover], codes of its own bits. A layer without a cover hides all that lies under it."""
        kind = np.uint8 if self.bits == 8 else np.uint16
        out = np.zeros((self.h, self.w, 4), kind)
        out[..., 3] = np.iinfo(kind).max
        if not self.h or not self.w:
            return out
        with open(self.file, 'rb') as f:
            for c, at, long in self.channels:
                if c not in (-1, 0, 1, 2) or long < 2:
                    continue
                f.seek(at)
                how, data = struct.unpack('>H', f.read(2))[0], f.read(long - 2)
                out[..., c] = _undone(how, data, self.h, self.w, self.bits, self.big)
        return out


def _undone(how, data, h, w, bits, big):
    kind, wide = ('>u2', 2 * w) if bits == 16 else ('u1', w)
    if how == 0:
        raw = data
    elif how == 1:
        many = np.frombuffer(data, '>u4' if big else '>u2', h).astype(np.int64)
        at = np.cumsum(np.append(4 * h if big else 2 * h, many))
        if at[-1] > len(data):
            raise ValueError('its dots are cut short')
        raw = b''.join(unpacked(data[a:b], wide) for a, b in zip(at[:-1], at[1:]))
    elif how in (2, 3):
        try:
            raw = zlib.decompressobj().decompress(data, h * wide + 1)
        except zlib.error as why:
            raise ValueError(f'its dots cannot be unpacked: {why}') from None
    else:
        raise ValueError(f'its dots are packed in a way that the layout does not name: {how}')
    if len(raw) < h * wide:
        raise ValueError('its dots are cut short')
    a = np.frombuffer(raw, kind, h * w).reshape(h, w)
    if how == 3:
        a = np.cumsum(a, 1, dtype=np.uint64) % (1 << bits)
    return a


class File(NamedTuple):
    width: int
    height: int
    bits: int
    dots: float | None                              # a mm
    xmp: bytes
    layers: list                                    # Found, the lowest first
    flat: object                                    # a function: [h, w, 3]


def read(path):
    """What lies in a file with layers. ValueError, in words, for one that is something else or is not whole."""
    with open(path, 'rb') as f:
        end = f.seek(0, io.SEEK_END)
        f.seek(0)
        r = _Reader(f, end)
        if end < 26 or r.take(4) != b'8BPS':
            raise ValueError('it is no file with layers of this kind (.psd or .psb)')
        version, channels, H, W, bits, mode = r.get('H6xHIIHH')
        if version not in (1, 2):
            raise ValueError(f'it is of version {version}, and the layout has 1 and 2')
        if bits not in (8, 16) or mode != 3:
            raise ValueError(f'it has {bits} bits and colours of kind {mode}: this reader takes red, green and blue of 8 or 16 bits')
        big = version == 2
        wide = 'Q' if big else 'I'
        r.skip(r.get('I'))
        stop = r.get('I') + r.tell()
        dots, xmp = None, b''
        while r.tell() < stop:
            if r.take(4) not in (b'8BIM', b'MeSa', b'AgHg', b'PHUT', b'DCSR'):
                raise ValueError('its list of notes is broken')
            number = r.get('H')
            r.skip((n := r.get('B')) + (n + 1) % 2)
            data = r.take(r.get('I'))
            r.skip(min(len(data) % 2, stop - r.tell()))
            if number == 1005 and len(data) >= 16:
                dots = struct.unpack('>I', data[:4])[0] / 65536 / 25.4
            elif number == 1060:
                xmp = data
        long = r.get(wide)
        stop = r.tell() + long
        if stop > end:
            raise ValueError('it is cut short, or a length in it is wrong')
        layers = []
        if long:
            n = r.get(wide)
            here = r.tell()
            if here + n > stop or 0 < stop - here - n < 4:
                raise ValueError('its layers end behind their own part of the file: a length in it is wrong')
            if n:
                layers = _layers(r, path, bits, big, here + n)
            f.seek(here + n)
            if stop - r.tell() >= 4:
                r.skip(r.get('I'))
            while stop - r.tell() >= 12:
                sign, key = r.take(4), r.take(4)
                if sign not in (b'8BIM', b'8B64'):
                    raise ValueError('what stands behind its layers is broken, or a length in it is wrong')
                n = r.get('Q' if big and key in LONG else 'I')
                here = r.tell()
                if key in (b'Lr16', b'Layr') and n and not layers:
                    layers = _layers(r, path, bits, big, here + n)
                if here + n > stop:
                    raise ValueError('it is cut short, or a length in it is wrong')
                f.seek(min(here + n + -n % 4, stop))
        f.seek(stop)
        begin = stop + 2
        how = r.get('H')
        size = channels * H * W * bits // 8
        if how == 1:
            wide = 4 if big else 2
            size = wide * H * channels
            if begin + size <= end:
                size += int(np.frombuffer(f.read(size), f'>u{wide}').sum())
        if how in (0, 1) and end - begin != size:
            # One byte too many tells as much as one too few: a length before it is wrong, and every dot would be read from beside its place.
            raise ValueError('its flat picture has more bytes or fewer than its size asks for: it is cut short, or a length in it is wrong')

    def flat():
        out = np.empty((H, W, 3), np.uint16 if bits == 16 else np.uint8)
        with open(path, 'rb') as f:
            if how == 0:
                for c in range(3):
                    f.seek(begin + c * H * W * bits // 8)
                    for y in range(0, H, 256):
                        h = min(256, H - y)
                        out[y:y + h, :, c] = np.frombuffer(f.read(h * W * bits // 8), '>u2' if bits == 16 else 'u1').reshape(h, W)
                return out
            if how != 1:
                raise ValueError(f'its flat picture is packed in a way that this reader does not take: {how}')
            f.seek(begin)
            size = 4 if big else 2
            many = np.frombuffer(f.read(size * H * channels), f'>u{size}').astype(np.int64)
            for c in range(3):
                for y in range(H):
                    out[y, :, c] = np.frombuffer(unpacked(f.read(int(many[c * H + y])), W * bits // 8), '>u2' if bits == 16 else 'u1')
        return out
    return File(W, H, bits, dots, xmp, _in_folders(layers), flat)


def _layers(r, path, bits, big, stop):
    many = abs(r.get('h'))
    records = []
    for _ in range(many):
        rect = r.get('4i')
        channels = [r.get('hQ' if big else 'hI') for _ in range(r.get('H'))]
        if r.take(4) != b'8BIM':
            raise ValueError('its list of layers is broken')
        blend = r.take(4)
        opacity, clipped, flags, _ = r.get('4B')
        end = r.get('I') + r.tell()
        odd = ['it is cut by the layer under it'] if clipped else []
        n = r.get('I')
        odd += ['it has a mask'] if n else []
        r.skip(n)
        ranges = r.take(r.get('I'))
        odd += ['it is mixed in by brightness'] if ranges != (b'\0\0\xff\xff' * len(ranges))[:len(ranges)] else []
        n = r.get('B')
        name = r.take(n).decode('mac_roman')
        r.skip(-(n + 1) % 4)
        folder = 0
        while end - r.tell() >= 12:
            if r.take(4) not in (b'8BIM', b'8B64'):
                break
            key = r.take(4)
            n = r.get('Q' if big and key in LONG else 'I')
            data = r.take(n)
            if key == b'luni' and n >= 4:
                name = data[4:4 + 2 * struct.unpack('>I', data[:4])[0]].decode('utf-16-be', 'replace').rstrip('\0')
            elif key in (b'lsct', b'lsdk') and n >= 4:
                folder = struct.unpack('>I', data[:4])[0]
            elif key == b'iOpa' and n:
                odd += [f'only {100 * data[0] / 255:.0f} in 100 of its own dots show'] if data[0] < 255 else []
            elif key == b'knko' and n:
                odd += ['it makes a hole in what lies under it'] if data[0] else []
            elif key == b'brst':
                odd += ['it leaves out some of its colours'] if data else []
            elif key in CHANGES:
                odd += [CHANGES[key]] if CHANGES[key] not in odd else []
            elif key not in SILENT:
                odd.append(f'it holds something that this reader does not know, {key.decode("ascii", "replace")!r}')
        if r.tell() > end:
            raise ValueError('its list of layers is broken')
        r.skip(end - r.tell())
        if rect[2] < rect[0] or rect[3] < rect[1]:
            raise ValueError(f'the layer {name!r} ends before it begins')
        records.append((rect, channels, name, flags, opacity, blend, odd, folder))
    out = []
    for rect, channels, name, flags, opacity, blend, odd, folder in records:
        at = []
        for c, n in channels:
            at.append((c, r.tell(), n))
            r.skip(n)
        out.append(Found(path, rect, at, name, flags, opacity, blend, bits, big, odd, folder))
    if r.tell() > stop + 3:
        raise ValueError('its layers are longer than it says')
    if r.tell() < stop and any(r.take(stop - r.tell())):
        raise ValueError('its layers are shorter than it says, or a length in it is wrong')
    return out


def _in_folders(records):
    """The layers alone, each told in which folders it lies. A folder's name comes above what lies in it, so it is read from the top."""
    out, round_ = [], []
    for one in reversed(records):
        if one.folder in (OPEN, SHUT):
            round_.append(one)
        elif one.folder == END:
            if not round_:
                raise ValueError('a folder in it ends twice')
            round_.pop()
        else:
            one.group = tuple(f.name for f in round_)
            one.hidden = one.hidden or any(f.hidden for f in round_)
            for f in round_:
                one.opacity *= f.opacity
                one.odd = one.odd + [f'of its folder {f.name!r}: {word}' for word in f.odd]
            out.append(one)
    return out[::-1]
