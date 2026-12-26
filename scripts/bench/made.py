"""The made stack: a small beetle that a program draws, as a camera would have written it.

Every example of the help runs on it. It is no photograph and holds nothing of anybody's. The same
program writes the same bytes on every PC: whole numbers, and of the rest only sums, products,
quotients and square roots, which every processor rounds alike (no sine, no power, no library blur).
It shows that a call runs and does what its page says. It never shows that a picture is good.

What a real stack has and this one has too: files on their side, with a border that is no picture;
a colour mosaic, a black level and a white level; four shots a plane, each moved by one pixel, with
the run's own list of them; the camera's noise; planes that grow and wander, along a curve; light
that spreads out of focus, also from under a hair; glints far over white; one struck pixel.
What it lacks is in `Made.lacks`.
"""
import concurrent.futures
import hashlib
import json
import os
import pathlib
import shutil
import struct
import tempfile

import numpy as np

from . import closed
from .help import call

WIDE, HIGH = 1000, 1250                 # the upright picture, pixels. Under 960 a side the engine cannot place planes
SIDE = (8, 16)                          # the file's border that is no picture, pixels: its x, its y
LIT = 4                                 # so many pixels of it, next to the picture, hold light
OUT = 32                                # drawn round the picture, so that a moved plane has something
PLANES = 16
BLACK, WHITE = 512, 15360               # sensor steps, as the A7CR writes them
GAIN, READ = 0.404, 1.334               # steps an electron, and steps of read noise, at ISO 100
NEUTRAL = (0.5, 1.0, 0.625)             # what the camera makes of a white card
MEMBERS = ((0, 0), (1, 0), (1, 1), (0, 1))
BLURS = (1, 2, 3, 4, 6, 8, 11, 15, 20, 27)   # the first is the lens at its best
FINE = 64                               # one sensor step in the whole numbers that are blurred


def _px(x, y):
    """The animal is drawn on a sheet of its own; 1.7 pixels go to one of the sheet's units."""
    return round((x + 38) * 1.7), round((y - 20) * 1.7)


# x, y in the first plane, upright.
PLACES = {n: _px(*p) for n, p in {
    'pit': (180, 430), 'mirror': (314, 440), 'glint': (322, 470), 'hair': (127, 236),
    'crumb': (276, 226), 'claw': (57, 66), 'torn end': (440, 122), 'cut leg': (-12, 337),
    'dark foot': (450, 725), 'plain skin': (222, 600), 'ground': (490, 560), 'struck pixel': (232, 520),
}.items()}
PARTS = {n: [_px(*p) for p in points] for n, points in {        # points round five parts
    'head': [(206, 110), (222, 74), (290, 74), (306, 110), (290, 146), (222, 146)],
    'shield': [(152, 215), (180, 160), (256, 141), (332, 160), (360, 215), (332, 268), (180, 268)],
    'left wing': [(255, 258), (190, 280), (135, 360), (116, 470), (150, 600), (210, 672), (255, 686)],
    'right wing': [(257, 258), (322, 280), (377, 360), (396, 470), (362, 600), (302, 672), (257, 686)],
    'left front foot': [(42, 40), (76, 40), (82, 98), (54, 98)],
}.items()}


def _rendered(x, y):
    """Where a place of the first plane stands in a finished picture. The merge lays every plane on the
    middle one and cuts off the edge that not all of them have. Measured on whole renders of the three
    passes: true to a pixel and a half at the corners."""
    return round((x - WIDE / 2) * 1.0445 + WIDE / 2 + 0.4), round((y - HIGH / 2) * 1.0445 + HIGH / 2 - 0.5)


class Made:
    """The made stack on disk: a small beetle that a program drew. `stack` is the folder of its shots,
    `single` the same with one shot a plane, `crossed` the same pose under a second light without
    glints (each written when it is first asked for); any call that takes a capture folder takes
    them. `places` and `parts` name what is drawn, `x, y` in the finished picture, upright. `sharp` is the plane that is sharp
    at each place, `planes` how many there are, `micrometres` the size of a pixel. `store` is a folder
    for what the calls keep. `lacks` lists what real stacks have and this one does not."""

    lacks = ('a lens with faults: no colour fringes, no dark corners, no sharper middle',
             'a true blur: light spreads as a tent, not as the disc of an iris',
             'turns between planes, lamp steps, a subject that sways within a group of four',
             'short exposures, hot pixels, dust on the sensor, the camera rows that blue borrows',
             'more than one surface at a pixel, but for the hair',
             'a fault put into the merge on purpose, for calls that look for one',
             'a picture larger than a window: every window of it is the whole picture, so w.worst is None: a 0 would prove nothing')
    planes, micrometres = PLANES, 4.0
    places = {n: _rendered(*p) for n, p in PLACES.items()}
    parts = {n: [_rendered(*p) for p in points] for n, points in PARTS.items()}

    def __init__(self, folder):
        self.folder = pathlib.Path(folder)
        self.store = self.folder / 'store'
        self.stack = self._pass('stack')
        self.sharp = json.loads((self.stack / 'made.json').read_text())['sharp']

    @property
    def crossed(self):
        return self._pass('crossed')

    @property
    def single(self):
        return self._pass('single')

    def _pass(self, name):
        """The folder of one pass, written under another name first, so that half a pass never counts."""
        folder = self.folder / name
        if not (folder / 'made.json').is_file():
            part = pathlib.Path(tempfile.mkdtemp(prefix=f'{name}-', suffix='.part', dir=_there(self.folder)))
            try:
                if name == 'single':
                    _alone(self.stack, part)
                else:
                    _write(part, crossed=name == 'crossed')
                try:
                    part.rename(folder)
                except OSError:                     # another process has written the same bytes meanwhile
                    if not (folder / 'made.json').is_file():
                        raise
            finally:
                shutil.rmtree(part, ignore_errors=True)
        return folder


def home():
    """Where the bench keeps what it makes: BENCH_STORE, or a folder of its own among the temporary
    files."""
    h = closed.folder(os.environ.get('BENCH_STORE') or pathlib.Path(tempfile.gettempdir()) / 'strehl-bench')
    h.mkdir(parents=True, exist_ok=True)
    return h


@call
def made_stack(folder=None):
    """Writes the small beetle that every example runs on, and opens it. It is no photograph.

    When: I want to try a call, or show a fault, without touching anybody's capture.
    Changes: a folder of its own among the bench's files. Delete that folder, and the next call writes the same
        bytes again. It never asks.
    Group: Beside the calls
    Asked as: example, sample, test stack, synthetic, toy, practice, try it out, demo, made beetle, fake
    Arguments:
        folder (a folder): where to write it, and never inside a capture. Without one, BENCH_STORE, or else the
            temporary files.
    Example:
        m = made_stack()
        print(m.stack)                                   # the folder of its shots, as a rig writes them
        print(m.places['pit'], m.sharp['pit'])           # where a pit is, x and y upright, and its sharp plane
        m
    Gives: the made stack: .stack, .single and .crossed are capture folders; .places, .parts, .sharp and
        .micrometres say what is true of it; .store is a folder to work in. help(m) says more.
    Costs: some 160 MB of disk for each of .stack and .crossed, a tenth of it for .single. No graphics card.
    Cannot: show that a picture is good: its glints and its blur are kinder than real ones, and m.lacks lists
        what it has not. For that take a real stack.
    Near: window, help
    """
    key = hashlib.sha256(pathlib.Path(__file__).read_bytes().replace(b'\r\n', b'\n')).hexdigest()[:12]
    folder = closed.folder(folder or home()) / f'made-{key}'
    _there(folder / 'store')
    return Made(folder)


def _each(f, all_):
    """f of each, side by side. No answer depends on another, so their order changes no byte."""
    with concurrent.futures.ThreadPoolExecutor(6) as pool:
        return list(pool.map(f, all_))


def _there(folder):
    folder.mkdir(parents=True, exist_ok=True)
    return folder


# ---- the animal --------------------------------------------------------------------------------

def _raw(seed, n):
    """`n` whole numbers under 65536. The stream of PCG64 is the same in every numpy."""
    words = np.random.PCG64(seed).random_raw((n + 3) // 4)
    return words.astype('<u8').view('<u2')[:n].astype(np.int64)


def _box(a, r, axis):
    """Sums over 2 r + 1 whole numbers along an axis; the edge goes on past the edge."""
    if r == 0:
        return a
    a = np.moveaxis(a, axis, -1)
    n = a.shape[-1]
    at = np.clip(np.arange(-r - 1, n + r), 0, n - 1)
    sums = np.cumsum(a[..., at], axis=-1)
    return np.moveaxis(sums[..., 2 * r + 1:] - sums[..., :n], -1, axis)


def _spread(a, r):
    """Whole numbers in, their mean under a tent of half width 2 r out."""
    for axis in (-1, -2, -1, -2):
        a = _box(a, r, axis)
    return a / float((2 * r + 1) ** 4)


def _texture(seed, r, shape):
    """Grain of about 2 r + 1 pixels, mean 0, most of it within 1 either way."""
    a = _raw(seed, shape[0] * shape[1]).reshape(shape) - 32768
    a = _box(_box(a, r, 0), r, 1)
    return a / (np.sqrt(np.mean(np.cumsum((a * a).ravel())[-1:] / a.size)) * 1.5)


def _near(x, y, points):
    """How far each pixel is from a line through `points`, and how far along it lies, 0 to 1."""
    best, along = np.full(x.shape, 1e9), np.zeros(x.shape)
    for k, ((ax, ay), (bx, by)) in enumerate(zip(points, points[1:])):
        dx, dy = float(bx - ax), float(by - ay)
        t = np.clip(((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy), 0, 1)
        ex, ey = x - ax - t * dx, y - ay - t * dy
        d = np.sqrt(ex * ex + ey * ey)
        along = np.where(d < best, (k + t) / (len(points) - 1), along)
        best = np.minimum(best, d)
    return best, along


def _animal(crossed):
    """Light (three colours, sensor steps for a white card's green), height (planes) and outline of
    the beetle, then the hair's light and outline. Upright, with OUT pixels round the picture."""
    y, x = np.mgrid[-OUT:HIGH + OUT, -OUT:WIDE + OUT]
    y, x = y / 1.7 + 20, x / 1.7 - 38                           # on the sheet
    light, high, there = np.zeros((3, *x.shape)), np.zeros(x.shape), np.zeros(x.shape, bool)
    grain, broad = _texture(11, 1, x.shape), _texture(12, 9, x.shape)

    def lay(where, colour, z):
        for c in range(3):
            light[c] = np.where(where, colour[c], light[c])
        high[:] = np.where(where, z, high)
        there[:] |= where

    skin = 1 + 0.35 * grain + 0.15 * broad
    legs = [([(170, 215), (90, 160), (60, 74)], 7), ([(342, 215), (422, 160), (440, 118)], 7),
            ([(140, 380), (50, 350), (-110, 317)], 7), ([(372, 380), (455, 350), (482, 400)], 7),
            ([(160, 600), (80, 660), (62, 735)], 7), ([(352, 600), (432, 660), (452, 735)], 7),
            ([(60, 78), (50, 62), (46, 50)], 3), ([(60, 78), (66, 62), (72, 50)], 3)]
    for k, (points, wide) in enumerate(legs):
        d, along = _near(x, y, points)
        lit = np.where((k == 5) & (along > 0.6), 0.03, 1) * (1 + 0.8 * (1 - d / wide))
        start, end = (8.5, 12.0) if k < 6 else (12.0, 12.5)
        lay(d < wide, [v * skin * lit for v in (230, 210, 170)], start + (end - start) * along)
    for cx, cy, a, b, top, rim in ((256, 110, 50, 40, 6.0, 9.5), (256, 470, 140, 216, 2.5, 10.0),
                                   (256, 215, 105, 74, 3.0, 9.0)):
        far = ((x - cx) / a) ** 2 + ((y - cy) / b) ** 2
        dome = np.sqrt(np.clip(1 - far, 0, 1))
        colour = [v * skin * (0.4 + 0.6 * dome) for v in (150, 260, 210)]
        lay(far < 1, colour, rim - (rim - top) * dome)
    wing = (np.abs(x - 256) > 2.5) & (y > 286) & there & (((x - 256) / 140) ** 2 + ((y - 470) / 216) ** 2 < 1)
    light *= np.where((np.abs(x - 256) <= 2.5) & (y > 288) & (y < 684), 0.15, 1)      # the seam
    shine = np.zeros(x.shape, bool)
    for cx in (198, 314):                                       # a mirror on each wing
        far = ((x - cx) / 26) ** 2 + ((y - 440) / 74) ** 2
        shine |= wing & (far < 1)
    dim = 0.1 if crossed else 1.0
    for c, v in enumerate((5200, 2300, 3400)):
        light[c] = np.where(shine, v * dim * (1 + 0.25 * broad + 0.1 * grain), light[c])
    where = _raw(21, 400)
    pits = [(180, 430)] + [(130 + 30 * i + int(where[9 * j + i]) % 9, 310 + 30 * j + int(where[9 * j + i + 200]) % 9)
                              for j in range(12) for i in range(9)]
    for k, (px, py) in enumerate(pits):
        if k and (px - pits[0][0]) ** 2 + (py - pits[0][1]) ** 2 < 24 ** 2:
            continue
        far = ((x - px) ** 2 + (y - py) ** 2) / 49.0
        floor = wing & (far < 1)
        for c in range(3):
            light[c] = np.where(floor, (22, 40, 32)[c] * skin, light[c])
        high += np.where(floor, 1.5 * (1 - far), 0)
    if not crossed:
        for k in range(26):                                     # glints, four times over white
            gx, gy = ((322, 470) if k == 0 else
                      ((198, 314)[k % 2] - 20 + int(where[300 + k]) % 41, 380 + int(where[330 + k]) % 121))
            spot = (x - gx) ** 2 + (y - gy) ** 2 < (3.0 if k % 3 == 0 else 1.2)
            light[:, spot & shine] = 60000
    cx, cy = 276, 226
    crumb = ((x - cx) / 9) ** 2 + ((y - cy) / 6) ** 2 + 0.5 * _texture(13, 3, x.shape) < 1
    lay(crumb, [v * (1 + 0.3 * grain) for v in (2500, 2300, 1900)], high - 0.6)
    d, _ = _near(x, y, [(88, 128), (112, 190), (127, 236), (150, 330)])
    hair = np.clip((1.3 - d) * 1.7, 0, 1)                              # one surface over another
    if crossed:
        light *= 0.7
    return light, high, there, np.array([1500.0, 1300.0, 1000.0])[:, None, None] * hair, hair


HAIR = 1.5                              # the hair's height, planes


class _Scene:
    """One light on the animal, blurred once to every width that a plane may need."""

    def __init__(self, crossed):
        light, high, there, hair, thick = _animal(crossed)
        light = light * np.array(NEUTRAL)[:, None, None]
        hair = hair * np.array(NEUTRAL)[:, None, None]
        whole = lambda a, k: np.floor(a * k + 0.5).astype(np.int64)
        body = (*whole(light, FINE), whole(there * 1.0, 16384))
        over = (*whole(hair, FINE), whole(thick, 16384))
        self.low = _each(lambda r: np.array([_spread(p, r) for p in body]), BLURS)
        self.fine = _each(lambda r: np.array([_spread(p, r) for p in over]), BLURS)
        # The height goes on past the outline, so that an edge spreads as its own side does.
        z, seen = np.where(there, high, 0), there * 1.0
        for r in (2, 6, 20, 60):
            zs, ns = _spread(whole(np.where(seen > 0, z, 0), 1024), r), _spread(whole(seen > 0, 1024), r)
            z = np.where(seen > 0, z, zs / np.maximum(ns, 1e-9))
            seen = np.where((seen > 0) | (ns > 1e-3), 1.0, 0.0)
        self.high = np.where(seen > 0, z, 12.0)

    def plane(self, k):
        """The light that falls on the sensor with focus at plane k: three colours, sensor steps."""
        body = self._at(self.low, 1 + 1.5 * np.abs(self.high - k))
        hair = self._at(self.fine, np.array(1 + 1.5 * abs(HAIR - k)))
        ground = np.array([4.0, 8.0, 6.0])[:, None, None]
        out = body[:3] / FINE + (1 - body[3] / 16384) * ground
        return hair[:3] / FINE + (1 - hair[3] / 16384) * out

    @staticmethod
    def _at(blurred, r):
        at = np.clip(np.searchsorted(BLURS, r, side='right') - 1, 0, len(BLURS) - 2)
        steps = np.array(BLURS, float)
        t = np.clip((r - steps[at]) / (steps[at + 1] - steps[at]), 0, 1)
        out = np.zeros_like(blurred[0])
        for k, b in enumerate(blurred):
            share = np.where(at == k, 1 - t, 0) + np.where(at + 1 == k, t, 0)
            if share.any():
                out += b * share
        return out


# ---- the camera --------------------------------------------------------------------------------

def _track(k, seed):
    """Where plane k lies: how much larger than the first, and moved by x, y pixels. It grows by
    3 in 100 over the stack and leaves its straight line by a seventh of that, as real ones do."""
    t = k / (PLANES - 1)
    j = (_raw(seed + k, 2) / 65535 - 0.5) * 0.3
    return 1 + 0.03 * (t - 0.56 * (t - t * t)), 1.2 * t * t + j[0], -0.7 * t + j[1]


def _cubic(a, at, axis):
    """`a` read between its samples along an axis, at places `at` (Catmull and Rom's cubic)."""
    k = np.floor(at).astype(int)
    t = at - k
    share = (t * (t * (2 - t) - 1) / 2, (t * t * (3 * t - 5) + 2) / 2,
             t * (t * (4 - 3 * t) + 1) / 2, t * t * (t - 1) / 2)
    out = 0
    for i, s in enumerate(share):
        s = s[:, None] if axis == 0 else s[None]
        out = out + np.take(a, np.clip(k + i - 1, 0, a.shape[axis] - 1), axis) * s
    return out


def _shot(light, grown, dx, dy, member, seed, struck):
    """One exposure as the file holds it: on its side, with its border, 16 bits."""
    wide, high = HIGH + 2 * SIDE[0], WIDE + 2 * SIDE[1]                 # the file's own
    signal = np.empty((high, wide))
    for sy in (0, 1):
        for sx in (0, 1):
            # The file's column c is the picture's row, counted from below; its row is the column.
            rows = HIGH - 1 - (np.arange(sx, wide, 2) - SIDE[0] - member[0]).astype(float)
            cols = (np.arange(sy, high, 2) - SIDE[1] - member[1]).astype(float)
            y = (rows - dy - HIGH / 2) / grown + HIGH / 2 + OUT
            x = (cols - dx - WIDE / 2) / grown + WIDE / 2 + OUT
            colour = light[(0, 1, 2)[sy + sx]]
            signal[sy::2, sx::2] = _cubic(_cubic(colour, y, 0), x, 1).T
    signal = np.maximum(signal, 0)
    if struck:
        x, y = PLACES['struck pixel']
        signal[x + SIDE[1], HIGH - 1 - y + SIDE[0]] += 3000
    bell = np.zeros(signal.size, np.int64)
    draws = _raw(seed, 12 * signal.size)
    for k in range(12):
        bell += draws[k * signal.size:(k + 1) * signal.size]
    noise = (bell / 65536 - 6).reshape(signal.shape) * np.sqrt(GAIN * signal + READ * READ)
    out = np.clip(np.floor(signal + noise + BLACK + 0.5), 0, WHITE).astype('<u2')
    # The border is no picture. Its innermost pixels hold light all the same: the check of a group of four
    # reads one pixel past the picture's edge, and refuses every group whose edge goes black there.
    y, x = SIDE[1] - LIT, SIDE[0] - LIT
    out[:y] = out[-y:] = 0
    out[:, :x] = out[:, -x:] = 0
    return out


def _file(samples):
    """The samples as a DNG, by the format's public list of tags."""
    high, wide = samples.shape
    # A plain screen's colours to the camera's: XYZ to linear sRGB, times the neutral.
    xyz = ((32406, -15372, -4986), (-9689, 18758, 415), (557, -2040, 10570))
    matrix = [v for row, n in zip(xyz, NEUTRAL) for c in row for v in (int(c * n), 10000)]
    text = lambda s: (2, s.encode() + b'\0')
    short = lambda *v: (3, struct.pack(f'<{len(v)}H', *v))
    long = lambda *v: (4, struct.pack(f'<{len(v)}I', *v))
    share = lambda *v: (5, struct.pack(f'<{len(v)}I', *v))
    signed = lambda *v: (10, struct.pack(f'<{len(v)}i', *v))
    start = 1024
    exif = {33434: share(1, 2), 33437: share(8, 1), 34855: short(100), 37386: share(100, 1)}
    tags = {254: long(0), 256: long(wide), 257: long(high), 258: short(16), 259: short(1),
            262: short(32803), 270: text('Made by a program. No photograph.'), 271: text('SONY'),
            272: text('ILCE-7CR'), 273: long(start), 274: short(1), 277: short(1), 278: long(high),
            279: long(2 * wide * high), 305: text('Strehl made stack'), 33421: short(2, 2),
            33422: (1, bytes((0, 1, 1, 2))), 34665: None, 50706: (1, bytes((1, 4, 0, 0))),
            50708: text('Strehl made stack'), 50714: short(BLACK), 50717: short(WHITE),
            50719: short(*SIDE), 50720: short(wide - 2 * SIDE[0], high - 2 * SIDE[1]),
            50721: signed(*matrix), 50728: share(1, 2, 1, 1, 5, 8), 50778: short(21)}
    size = {1: 1, 2: 1, 3: 2, 4: 4, 5: 8, 10: 8}

    def listed(tags, at):
        """One directory at `at`, and what does not fit into it, behind it."""
        far, rows = b'', b''
        behind = at + 2 + 12 * len(tags) + 4
        for tag, (kind, data) in sorted(tags.items()):
            rows += struct.pack('<HHI', tag, kind, len(data) // size[kind])
            if len(data) <= 4:
                rows += data.ljust(4, b'\0')
            else:
                rows += struct.pack('<I', behind + len(far))
                far += data + b'\0' * (len(data) % 2)
        return struct.pack('<H', len(tags)) + rows + bytes(4) + far

    tags[34665] = long(0)
    inner = 8 + len(listed(tags, 8))
    tags[34665] = long(inner)
    head = b'II*\0\x08\0\0\0' + listed(tags, 8) + listed(exif, inner)
    assert len(head) <= start
    return head.ljust(start, b'\0') + samples.tobytes()


def _journal(folder, listed):
    """What a capture run writes beside its shots: which belong together, and that they arrived."""
    lines = [{'event': 'capture_buffered', 'data': {'target': 1000 + 50 * k, 'response': {'files': files}}}
             for k, files in enumerate(listed)]
    came = [{'logical_name': f['name'], 'sha256': f['sha256'], 'durable': True, 'ok': True}
            for files in listed for f in files]
    for name, rows in (('events.jsonl', lines), ('transfer-receipts.jsonl', came)):
        (folder / name).write_text(''.join(json.dumps(r) + '\n' for r in rows), newline='\n')


def _write(folder, crossed):
    """One pass: its shots, its journal, and what is true of it."""
    scene, seed = _Scene(crossed), 5000 if crossed else 1000

    def shots(k):
        light, files = scene.plane(k), []
        grown, dx, dy = _track(k, seed)
        for m, member in enumerate(MEMBERS):
            data = _file(_shot(light, grown, dx, dy, member, seed + 100 + 4 * k + m,
                               not crossed and (k, m) == (3, 2)))
            name = f'made-{4 * k + m:04}.ARW'
            (folder / name).write_bytes(data)
            files.append({'name': name, 'plane': k, 'sha256': hashlib.sha256(data).hexdigest(),
                          'group_id': f'made-{k:02}', 'member_index': m + 1, 'members': 4})
        return files

    listed = _each(shots, range(PLANES))
    _journal(folder, listed)
    sharp = {n: round(HAIR if n == 'hair' else float(scene.high[y + OUT, x + OUT]))
             for n, (x, y) in PLACES.items() if n != 'ground'}
    # Where each plane was laid: how much it has grown about the middle, and its shift in x and y.
    track = [_track(k, seed) for k in range(PLANES)]
    _true(folder, listed, sharp=sharp, track=track)


def _alone(stack, folder):
    """The first shot of every plane, as a rig writes a stack of single shots."""
    truth = json.loads((stack / 'made.json').read_text())
    listed = [[f | {'group_id': '', 'members': 1}] for f in truth['files'] if f['member_index'] == 1]
    for files in listed:
        shutil.copyfile(stack / files[0]['name'], folder / files[0]['name'])
    _journal(folder, listed)
    _true(folder, listed, sharp=truth['sharp'], track=truth['track'])


def _true(folder, listed, **more):
    files = [f for plane in listed for f in plane]
    all_ = hashlib.sha256(''.join(f['name'] + f['sha256'] for f in files).encode()).hexdigest()
    (folder / 'made.json').write_text(json.dumps(more | {'shots': all_, 'files': files}, indent=1), newline='\n')
