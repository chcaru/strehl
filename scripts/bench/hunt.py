"""The hunt: every pixel of a finished picture, with faults hidden in a copy.

It tells a finder what it did not see. The faults go into a copy that lies in memory while the views are drawn. No
file that anybody exports is made from it.
"""
import csv
import importlib.util
import json
import pathlib
import re
import secrets
import textwrap
import time

import cv2
import numpy as np

from . import photograph as ph
from .look import AMBER, BAR, DIM, INK, _curve, _light, gone_black, save, seal, unseal

VIEW, SHARED = 1200, 40                             # 1,200 px a view, forty of them shared with the next
HALF, SHEET = 90, 48                                # a piece on the answer's sheets, and how many stand on one
PATCH = 200                                         # a kind of fault gets 401 x 401 px round its place
STRENGTHS = ('weak', 'middle', 'strong')


# ---- kinds of fault ----
# A kind is a function of (patch, strength, rng): `patch` [401, 401, 3], codes from 0 to 1, the place in its middle;
# `strength` 0, 1 or 2. It gives the changed patch and how large the fault is, in pixels. A name that begins with
# 'ground:' lies on the ground, any other on the subject. A file for `kinds=` holds a dict KINDS of such functions. Its
# name is all that a hunter is told afterwards, so it says what to look for.

def _disc(radius, soft, rng):
    y, x = np.mgrid[-PATCH:PATCH + 1, -PATCH:PATCH + 1].astype(np.float32)
    t, longer = rng.uniform(0, np.pi), rng.uniform(1, 1.6)
    u, v = x * np.cos(t) + y * np.sin(t), (-x * np.sin(t) + y * np.cos(t)) * longer
    return np.clip((radius - np.hypot(u, v)) / max(soft, 1) + .5, 0, 1)[..., None]


def _laid(a, new, m):
    return np.clip(a * (1 - m) + new * m, 0, 1)


def flat_patch(a, s, rng):
    r = (22, 36, 55)[s]
    return _laid(a, cv2.GaussianBlur(a, (0, 0), r / 4), _disc(r, 4, rng)), r


def false_hue(a, s, rng):
    r, t = (22, 36, 55)[s], (.35, .55, .8)[s]
    tint = np.where(np.arange(3) == rng.integers(3), 1.5, .75)
    return _laid(a, a * (1 - t) + t * a.mean(2, keepdims=True) * tint, _disc(r, 4, rng)), r


def repeated_repair(a, s, rng):
    r = (26, 38, 55)[s]
    t = rng.uniform(0, 2 * np.pi)
    move = np.float32([[1, 0, 2.2 * r * np.cos(t)], [0, 1, 2.2 * r * np.sin(t)]])
    return _laid(a, cv2.warpAffine(a, move, a.shape[1::-1], borderMode=cv2.BORDER_REFLECT), _disc(r, 5, rng)), r


def step_in_light(a, s, rng):
    r = (22, 36, 55)[s]
    return _laid(a, a * (1.12, 1.22, 1.4)[s], _disc(r, 1, rng)), r


def crumb(a, s, rng, radii=(4, 7, 12), bright=(.6, .8, 1)):
    r = radii[s]
    y, x = np.mgrid[-PATCH:PATCH + 1, -PATCH:PATCH + 1]
    n = cv2.GaussianBlur(rng.normal(size=a.shape[:2]).astype(np.float32), (0, 0), r / 2.2)
    n /= n.std()
    m = np.clip((1 - np.hypot(x, y) / r + .35 * n) * r / 2, 0, 1) * (np.hypot(x, y) < 2.5 * r)
    colour = np.array([.62, .56, .46]) * bright[s]
    return _laid(a, colour * (1 + .18 * n[..., None]), m[..., None]).astype(np.float32), r


def fibre(a, s, rng):
    long, wide = (90, 130, 190)[s], (1.6, 2.2, 3)[s]
    t, turn, bend = np.linspace(-1, 1, 60), rng.uniform(0, np.pi), rng.uniform(-.35, .35)
    u, v = t * long / 2, bend * long * (t ** 2 - .4)
    pts = np.stack([u * np.cos(turn) - v * np.sin(turn), u * np.sin(turn) + v * np.cos(turn)], 1) + PATCH
    big = np.zeros((4 * a.shape[0], 4 * a.shape[1]), np.uint8)
    cv2.polylines(big, [np.round(pts * 4).astype(np.int32)], False, 255, max(1, round(wide * 4)), cv2.LINE_AA)
    m = cv2.resize(big, a.shape[1::-1], interpolation=cv2.INTER_AREA).astype(np.float32)[..., None] / 255
    return _laid(a, np.array([.75, .74, .7], np.float32), m * (.4, .6, .85)[s]), long / 2


def coloured_dot(a, s, rng):
    r = (1.2, 1.8, 2.6)[s]
    y, x = np.mgrid[-PATCH:PATCH + 1, -PATCH:PATCH + 1]
    m = np.clip(r - np.hypot(x, y) + .5, 0, 1)[..., None].astype(np.float32)
    return _laid(a, np.array([[1, .1, .1], [.1, 1, .15], [.25, .2, 1]], np.float32)[rng.integers(3)], m), r


def speck_on_ground(a, s, rng):
    return crumb(a, s, rng, (2, 4, 7), (.25, .5, .9))


KINDS = {'soft patch without grain or detail': flat_patch, 'round patch of a wrong colour': false_hue,
         'patch that repeats what lies beside it': repeated_repair, 'patch lighter than its surroundings, hard edge': step_in_light,
         'pale crumb of dust on the surface': crumb, 'thin pale fibre lying across': fibre,
         'single small dot of pure colour': coloured_dot, 'ground: small pale speck on the ground': speck_on_ground}


def _kinds(file):
    if file is None:
        return KINDS
    if isinstance(file, dict):
        return file
    spec = importlib.util.spec_from_file_location('kinds_of_fault', file)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.KINDS


# ---- planting ----

def _where(a):
    """The subject, well inside, and the ground near it: small masks, one value for 8 x 8 px."""
    h, w = a.shape[:2]
    lum = np.asarray(a[4::8, 4::8]).max(2) / 65535
    small = np.zeros((-(-h // 8), -(-w // 8)), np.uint8)
    edge = np.concatenate([lum[:3].ravel(), lum[-3:].ravel(), lum[:, :3].ravel(), lum[:, -3:].ravel()])
    small[:lum.shape[0], :lum.shape[1]] = lum > max(.02, 1.5 * float(np.median(edge)))
    if not .02 < small.mean() < .98 or np.median(edge) > .1:
        return np.ones_like(small), np.zeros_like(small)       # the ground is not dark: the whole picture is the subject
    close = cv2.morphologyEx(small, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    grow = lambda n: cv2.dilate(close, np.ones((n, n), np.uint8))
    return cv2.erode(close, np.ones((9, 9), np.uint8)), grow(61) - grow(13)


def plant(a, n, kinds=None, seed=None):
    """`n` faults in `a` itself, 16-bit codes. Gives the list of them."""
    kinds = _kinds(kinds)
    rng = np.random.default_rng(seed)
    inner, near = _where(a)
    h, w = a.shape[:2]
    if min(h, w) < 2 * PATCH + 2:
        raise ValueError(f'a picture of {w} x {h} is too small to hide faults in')
    names = list(kinds)
    if len(names) * 3 < n:
        turns = [names[i % len(names)] for i in range(-(-n // 3))]
    else:
        turns = [names[i] for i in rng.permutation(len(names))[:-(-n // 3)]]
    room = np.sqrt(max(inner.sum(), 1) * 64 / n)
    apart = min(260, .55 * room)                    # so far from one another that one call cannot mean two
    wanted = [(k, s) for k in turns for s in range(3)][:n]
    key = []
    for kind, s in wanted:
        ys, xs = np.nonzero(near if kind.startswith('ground:') and near.any() else inner)
        for attempt in range(600):
            i = rng.integers(len(ys))
            x, y = int(xs[i] * 8 + 4), int(ys[i] * 8 + 4)
            if not (PATCH <= x < w - PATCH and PATCH <= y < h - PATCH):
                if attempt < 400 or not (70 <= x < w - 70 and 70 <= y < h - 70):
                    continue
            if any(np.hypot(x - f['x'], y - f['y']) < apart for f in key):
                continue
            box = np.s_[max(0, y - PATCH):y + PATCH + 1, max(0, x - PATCH):x + PATCH + 1]
            part = a[box]
            full = cv2.copyMakeBorder(part, max(0, PATCH - y), max(0, y + PATCH + 1 - h), max(0, PATCH - x),
                                      max(0, x + PATCH + 1 - w), cv2.BORDER_REFLECT)
            new, size = kinds[kind](full.astype(np.float32) / 65535, s, rng)
            new = np.round(np.clip(new, 0, 1) * 65535).astype(np.uint16)
            j, i = max(0, PATCH - y), max(0, PATCH - x)
            new = new[j:j + part.shape[0], i:i + part.shape[1]]
            change = np.abs(new.astype(np.int32) - part).max(2) / 257
            seen = float(np.sort(change, axis=None)[-9:].mean())
            if seen < 3:                            # what changes nothing is no fault: nobody can be blamed for it
                continue
            a[box] = new
            key.append({'kind': kind, 'strength': STRENGTHS[s], 'x': x, 'y': y, 'size': round(float(size), 1),
                        'change': round(seen, 1)})
            break
        else:
            raise ValueError(f'no room for {n} faults: {kind} found no place. Take a smaller plant=')
    return key


def reach(fault):
    """How far from a fault's middle a call still means it, in pixels. A kind cannot make itself easy by a large size."""
    return min(max(60, fault['size']), 120)


# ---- views ----

def begin(side, S, plant=0, kinds=None, over=None, beside=(), zoom=1):
    """`look(what, at='all', plant=24)`."""
    if side.picture is None:
        raise ValueError("the hunt goes over a finished picture: a photograph, a kept name or a file")
    if zoom not in (1, 2, 4):
        raise ValueError("a hunt's zoom is 1, 2 or 4: every pixel is drawn as so many")
    file, frame = side.picture.finished()
    from .develop import _image
    real = _image(pathlib.Path(file))
    root = (S.folder if S is not None else ph.home()) / 'hunts'
    root.mkdir(parents=True, exist_ok=True)
    for n in range(1 + len(list(root.iterdir())), 9999):
        folder = root / f'{n:04d}'
        try:
            folder.mkdir()
            break
        except FileExistsError:
            pass
    shown = np.array(real)
    key = globals()['plant'](shown, plant, kinds, secrets.randbits(64)) if plant else []
    others = []
    for b in beside:
        other, _ = b.picture.finished()
        other = _image(pathlib.Path(other))
        if other.shape != real.shape:
            raise ValueError(f'{b.name} is not in the same frame as {side.name}: {other.shape} and {real.shape}')
        others.append((b.name, other))
    masks = [] if over is None else list(over) if isinstance(over, (list, tuple)) else [over]
    files = _views(shown, frame, folder, masks, zoom=zoom)
    for name, other in others:
        _views(other, frame, folder, masks, '-' + re.sub(r'[^\w. -]+', '-', name), only=files, zoom=zoom)
    _key(folder).parent.mkdir(exist_ok=True)       # not in the folder that a hunter is handed
    seal(_key(folder), {'faults': key, 'frame': frame and frame.note(), 'file': str(file), 'stack': S.name if S else None,
                         'size': [shown.shape[1], shown.shape[0]], 'views': len(files), 'picture': side.name, 'zoom': zoom,
                         'lost': gone_black(side.picture)})
    hunt = Hunt(folder)
    print(hunt)
    return hunt


def _key(folder):
    return folder.parents[1] / 'hunt-keys' / folder.name


def _views(a, frame, folder, masks, end='', only=None, zoom=1):
    from .look import _lines, cut_to
    H, W = a.shape[:2]
    side = VIEW // zoom
    files = {}
    n = 0
    for y in _steps(H, side):
        for x in _steps(W, side):
            n += 1
            c = a[y:y + side, x:x + side]
            if only is not None:
                if n not in only:
                    continue
            elif c[::4, ::4].max() <= 257:          # nothing there but black: said, not shown
                if c.max() <= 2 * 257:
                    continue
            v = _light(c)
            image = np.round(_curve(4 * v / (1 + 3 * v)) * 255).astype(np.uint8)       # shadows two stops up, white stays white
            corner = frame.rect[:2] if frame is not None and not frame.turn else (0, 0)
            for m in masks:
                if frame is not None and not frame.turn:
                    _lines(image, cut_to(m, (corner[0] + x, corner[1] + y), 1, image.shape[:2]))
            file = folder / f'view-{n:03d}{end}.png'
            save(file, _edged(image.repeat(zoom, 0).repeat(zoom, 1), x + corner[0], y + corner[1], zoom))
            files[n] = file
    return files


def _steps(n, side):
    if n <= side:
        return [0]
    k = -(-(n - side) // (side - SHARED))
    return [round(i * (n - side) / k) for i in range(k + 1)]


def _edged(image, x0, y0, zoom=1):
    h, w = image.shape[:2]
    out = np.full((h + BAR, w + BAR, 3), DIM, np.uint8)
    out[BAR:, BAR:] = image
    font, every = cv2.FONT_HERSHEY_SIMPLEX, 200 // zoom
    for v in range(-(-x0 // every) * every, x0 + w // zoom, every):
        u = BAR + (v - x0) * zoom
        cv2.line(out, (u, 20), (u, BAR - 1), INK, 1)
        cv2.putText(out, str(v), (u + 3, 17), font, .5, INK, 1, cv2.LINE_AA)
    for v in range(-(-y0 // every) * every, y0 + (h - 60) // zoom, every):
        u = BAR + (v - y0) * zoom
        t = np.full((20, 60, 3), DIM, np.uint8)
        cv2.putText(t, str(v), (3, 15), font, .5, INK, 1, cv2.LINE_AA)
        out[u:u + 60, 0:20] = np.rot90(t)
        cv2.line(out, (20, u), (BAR - 1, u), INK, 1)
    return out


# ---- the answer ----

class Hunt:
    """`files`, the views to open one after another; `enlarge(places)`, which draws some places larger; `score(found)`,
    which says what was not seen."""

    def __init__(self, folder):
        self.folder = pathlib.Path(folder)
        self.files = sorted(self.folder.glob('view-*.png'))
        key = unseal(_key(self.folder))
        self.planted, self.picture, self._size, self._views = len(key['faults']), key['picture'], key['size'], key['views']
        self.zoom, self._lost = key.get('zoom', 1), key.get('lost', [])
        self._turned = bool(key['frame'] and key['frame']['turn'])
        self._corner = (0, 0) if self._turned or not key['frame'] else \
            tuple(v - key['frame']['margin'] for v in key['frame']['crop'][:2])

    def __repr__(self):
        lines = [f'hunt {self.folder.name}: {self._views} view{"s" * (self._views != 1)} of {self.picture}, every pixel '
                 + (f'drawn as {self.zoom} x {self.zoom}' if self.zoom > 1 else 'at full size')
                 + ', shadows two stops lighter. Views that would hold nothing but black are left out.']
        lines += ['  ' + line for line in self._lost]
        if self._turned:
            lines.append("  The numbers along the edges are the turned picture's own, not the master's: "
                         "S.where('frame', x, y) gives the master's.")
        if self.planted:
            lines += [f'  {self.planted} faults are hidden in this copy, and in no file. Open every view, write down each place '
                      'that looks wrong, and then:',
                      "  h.score([(x, y, 'what it is'), ...])     in another process: S.hunts[-1].score(...)"]
        lines.append('  Too small to tell? h.enlarge([(x, y), ...]) draws places of these views four times as large.')
        return '\n'.join([*lines, '  open: ' + '\n        '.join(str(f) for f in self.files)])

    def enlarge(self, places, zoom=4):
        """Draw places of the views larger, by plain doubling of their pixels: what is hidden there is there too.

        Arguments: `places`, (x, y) or a list of them, read off the edges of the views; `zoom`, 2, 4 or 8."""
        from .look import Look, _pages, _tile
        if len(places) == 2 and all(isinstance(v, (int, float, np.number)) for v in places):
            places = [places]
        half, row = {2: 160, 4: 90, 8: 45}[zoom], []
        for x, y, *_ in places:
            u, v = int(x) - self._corner[0], int(y) - self._corner[1]
            image = self._from_views(u, v, half).repeat(zoom, 0).repeat(zoom, 1)
            row.append(_tile(image, (int(x) - half, int(y) - half, 2 * half, 2 * half), 1 / zoom, f'{x}, {y}', f'{zoom} times'))
        n = 1 + max((int(f.name[5:9]) for f in self.folder.glob('near-[0-9]*.png')), default=0)
        files = [f.replace(f.with_name(f'near-{n + i:04d}.png')) for i, f in enumerate(_pages([row], (self.folder, 9000)))]
        out = Look(files, [], [f'{len(row)} place{"s" if len(row) > 1 else ""} of hunt {self.folder.name}, {zoom} times as large'], [])
        print(out)
        return out

    def score(self, found):
        """Say what the finder missed, by kind and strength.

        Arguments: `found`, a list of places (x, y) or (x, y, 'words'), read off the edges of the views; or a
          text or CSV file with such lines."""
        calls = _calls(found)
        key = unseal(_key(self.folder))
        faults, corner = key['faults'], self._corner
        for f in faults:
            f['at'] = (f['x'] + corner[0], f['y'] + corner[1])
        pairs = sorted((float(np.hypot(x - f['at'][0], y - f['at'][1])), i, j) for i, f in enumerate(faults)
                       for j, (x, y, _) in enumerate(calls) if np.hypot(x - f['at'][0], y - f['at'][1]) <= reach(f))
        hit, used = {}, {}
        for _, i, j in pairs:                       # one call finds one fault, and one fault is found once
            if i not in hit and j not in used:
                hit[i], used[j] = j, i
        near = {j for _, _, j in pairs}
        w, h = key['size']
        chance = sum(1 - (1 - np.pi * reach(f) ** 2 / (w * h)) ** len(calls) for f in faults)
        plain = lambda f: {k: f[k] for k in ('kind', 'strength', 'at', 'size')}
        result = Score()
        result.found, result.planted, result.calls, result.chance = len(hit), len(faults), len(calls), chance
        result.hits = [plain(faults[i]) | {'call': calls[j]} for i, j in sorted(hit.items(), key=lambda q: q[1])]
        result.missed = [plain(f) for i, f in enumerate(faults) if i not in hit]
        result.unexplained = [calls[j] for j in range(len(calls)) if j not in near]
        strong = [i in hit for i, f in enumerate(faults) if f['strength'] == 'strong']
        lines = [f'found {len(hit)} of {len(faults)} hidden faults, the strong ones {sum(strong)} of {len(strong)}, with {len(calls)} '
                 f'calls. As many calls thrown at random would find {chance:.1f}.']
        if chance > .25 * len(hit) and hit:
            lines.append('  These calls were thrown, not seen: chance alone gives more than a quarter of this score.')
        kinds = list(dict.fromkeys(f['kind'] for f in faults))
        for kind in kinds:
            mine = [(f['strength'], i in hit) for i, f in enumerate(faults) if f['kind'] == kind]
            got = sum(ok for _, ok in mine)
            lines.append(f'  {kind}: {got} of {len(mine)}' + ('' if got == len(mine) else ', missed ' + ', '.join(
                s for s, ok in mine if not ok)) + ('   BLIND TO IT, or the picture is full of the same' if not got else ''))
        if result.hits:
            lines.append('  your calls that hit: ' + '; '.join(
                f'{m["call"][0]}, {m["call"][1]}{" " + repr(m["call"][2]) if m["call"][2] else ""} = {m["kind"]}, {m["strength"]}'
                for m in result.hits))
        if result.missed:
            lines.append('  missed at: ' + '; '.join(f'{m["at"][0]}, {m["at"][1]} ({m["kind"]}, {m["strength"]})' for m in result.missed))
        files = []
        if result.missed:
            files += self._sheets([(m['at'], f'{m["kind"]}, {m["strength"]}') for m in result.missed], key, 'missed')
            lines.append('  what they look like, with the clean picture at the right of each: ' + ', '.join(str(f) for f in files))
        if result.unexplained:
            lines.append(f'  {len(result.unexplained)} of your calls were not hidden by anybody. Each may be a real fault of the '
                         'picture, or the animal. They are drawn from the finished file here:')
            for i in range(0, len(result.unexplained), SHEET):
                part = result.unexplained[i:i + SHEET]
                files += self._sheets([((x, y), t or 'your call') for x, y, t in part], key, 'yours')
                lines.append(f'    {len(part)} drawn: {files[-1]}')
        lines.append('  This speaks of hidden faults only. A clean hunt proves no clean picture.')
        result.files, result.said = files, '\n'.join(lines)
        n = 1 + len(list(self.folder.glob('score-*.json')))
        if n > 1:
            result.said += f'\n  This hunt was scored {n - 1} time{"s" if n > 2 else ""} before: its answer was known. Begin a new one.'
        ph.write(self.folder / f'score-{n}.json', {
            'found': result.found, 'of': result.planted, 'calls': calls, 'hits': result.hits, 'missed': result.missed,
            'unexplained': result.unexplained, 'by chance': round(chance, 2), 'when': time.strftime('%Y-%m-%d %H:%M')})
        print(result.said)
        return result

    def _sheets(self, places, key, name):
        """Small pieces at full size: of what was hidden, with the finished file itself beside it; of the finder's own
        calls the file alone."""
        from .develop import _image
        file, missed = pathlib.Path(key['file']), name == 'missed'
        real = _image(file) if file.is_file() else None

        def clean(u, v):
            c = np.zeros((2 * HALF, 2 * HALF, 3), np.uint8)
            x0, y0 = max(0, u - HALF), max(0, v - HALF)
            part = real[y0:max(0, v + HALF), x0:max(0, u + HALF)] if real is not None else np.zeros(0)
            if part.size:
                k = _light(part)
                c[y0 - v + HALF:y0 - v + HALF + part.shape[0], x0 - u + HALF:x0 - u + HALF + part.shape[1]] = \
                    np.round(_curve(4 * k / (1 + 3 * k)) * 255)
            return c
        tiles = []
        for (x, y), words in places:
            u, v = int(x - self._corner[0]), int(y - self._corner[1])
            wide = 4 * HALF + 4 if missed else 2 * HALF
            c = np.full((2 * HALF, wide, 3), 90, np.uint8)
            c[:, :2 * HALF] = self._from_views(u, v, HALF) if missed else clean(u, v)
            if missed:
                c[:, 2 * HALF + 4:] = clean(u, v)
            lines = [f'{x}, {y}' + (' (the clean file is gone)' if real is None else ''), *textwrap.wrap(words, wide // 7)[:6]]
            t = np.full((14 * len(lines) + 6, wide, 3), DIM, np.uint8)
            for i, line in enumerate(lines):
                cv2.putText(t, line, (2, 13 + 14 * i), cv2.FONT_HERSHEY_SIMPLEX, .38, INK if i else AMBER, 1, cv2.LINE_AA)
            tiles.append(np.pad(np.vstack([c, t]), ((0, 0), (0, 6), (0, 0)), constant_values=DIM[0]))
        out, across, down = [], 4 if missed else 8, 6
        for k in range(0, len(tiles), across * down):
            page = tiles[k:k + across * down]
            rows = []
            for i in range(0, len(page), across):
                row = page[i:i + across]
                high = max(t.shape[0] for t in row)
                row = [np.pad(t, ((0, high - t.shape[0]), (0, 0), (0, 0)), constant_values=DIM[0]) for t in row]
                rows.append(np.hstack(row + [np.full_like(row[0], DIM[0])] * (min(across, len(page)) - len(row))))
            n = 1 + len(list(self.folder.glob(f'{name}-*.png')))
            out.append(self.folder / f'{name}-{n}.png')
            save(out[-1], np.vstack(rows))
        return out

    def _from_views(self, u, v, half):
        """A piece of the copy with what is hidden in it, at one pixel each, out of the views themselves."""
        w, h = self._size
        z, side = self.zoom, VIEW // self.zoom
        best, xs, ys = None, _steps(w, side), _steps(h, side)
        for j, y in enumerate(ys):
            for i, x in enumerate(xs):
                room = min(u - x, v - y, x + min(side, w) - u, y + min(side, h) - v)
                if best is None or room > best[0]:
                    best = room, j * len(xs) + i + 1, x, y
        _, n, x, y = best
        file = self.folder / f'view-{n:03d}.png'
        out = np.zeros((2 * half, 2 * half, 3), np.uint8)
        if file.is_file():
            a = cv2.imdecode(np.fromfile(file, np.uint8), cv2.IMREAD_COLOR)[BAR::z, BAR::z, ::-1]
            p, q = u - x, v - y
            x0, y0 = max(0, p - half), max(0, q - half)
            part = a[y0:max(0, q + half), x0:max(0, p + half)]
            if part.size:
                out[y0 - q + half:y0 - q + half + part.shape[0], x0 - p + half:x0 - p + half + part.shape[1]] = part
        return out


class Score:
    """`found` of `planted`, `calls`, `chance` (what as many calls find that were thrown), `hits`, `missed` (kind,
    strength, place), `unexplained`, `said`, `files`."""

    def __repr__(self):
        return self.said


def _calls(found):
    if isinstance(found, (str, pathlib.Path)):
        text = str(found)
        if '\n' not in text and pathlib.Path(text).is_file():
            text = pathlib.Path(text).read_text('utf-8-sig')
        found = [r for r in csv.reader(text.splitlines(), skipinitialspace=True) if r and r[0].strip().lstrip('-').isdigit()]
    out = []
    for f in found:
        if len(f) < 2:
            raise ValueError(f"{f!r}: a call is (x, y) or (x, y, 'what it is')")
        x, y = int(float(f[0])), int(float(f[1]))
        if all(abs(x - u) > 8 or abs(y - v) > 8 for u, v, _ in out):        # one place said twice is one call
            out.append((x, y, ', '.join(str(v) for v in f[2:])))
    return out


def key_for_checks(hunt):
    """The faults themselves. For the tests only: whoever hunts and reads this has no miss rate."""
    return json.loads(json.dumps(unseal(_key(hunt.folder))))
