"""The hunt: every pixel of a finished picture at full size, with faults hidden in a copy.

It tells a finder what it did not see. The faults go into a copy that lies in memory while the views are drawn. No
file that anybody exports is made from it.
"""
import csv
import importlib.util
import json
import pathlib
import secrets
import time

import cv2
import numpy as np

from . import photograph as ph
from .look import AMBER, BAR, DIM, INK, _curve, _light, save, seal, unseal

VIEW, STEP = 1200, 1160                             # 1,200 px a view, forty of them shared with the next
PATCH = 200                                         # a kind of fault gets 401 x 401 px round its place
STRENGTHS = ('weak', 'middle', 'strong')


# ---- kinds of fault ----
# A kind is a function of (patch, strength, rng): `patch` [401, 401, 3], codes from 0 to 1, the place in its middle;
# `strength` 0, 1 or 2. It gives the changed patch and how large the fault is, in pixels. A name that begins with
# 'ground:' lies on the ground, any other on the subject. A file for `kinds=` holds a dict KINDS of such functions.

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


KINDS = {'flat patch': flat_patch, 'false hue': false_hue, 'repeated repair': repeated_repair, 'step in light': step_in_light,
         'crumb': crumb, 'fibre': fibre, 'coloured dot': coloured_dot, 'ground: speck': speck_on_ground}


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


# ---- views ----

def begin(side, S, plant=0, kinds=None, over=None, beside=()):
    """`look(what, at='all', plant=24)`."""
    if side.picture is None:
        raise ValueError("the hunt goes over a finished picture: a photograph, a kept name or a file")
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
    files = _views(shown, frame, folder, masks)
    for name, other in others:
        _views(other, frame, folder, masks, f'-{name}', only=files)
    seal(folder / 'key', {'faults': key, 'frame': frame and frame.note(), 'file': str(file), 'stack': S.name if S else None,
                          'size': [shown.shape[1], shown.shape[0]], 'views': len(files), 'picture': side.name})
    hunt = Hunt(folder)
    print(hunt)
    return hunt


def _views(a, frame, folder, masks, end='', only=None):
    from .look import _lines, cut_to
    H, W = a.shape[:2]
    files = {}
    n = 0
    for y in _steps(H):
        for x in _steps(W):
            n += 1
            c = a[y:y + VIEW, x:x + VIEW]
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
            file = folder / f'view-{n:02d}{end}.png'
            save(file, _edged(image, x + corner[0], y + corner[1]))
            files[n] = file
    return files


def _steps(n):
    if n <= VIEW:
        return [0]
    k = -(-(n - VIEW) // STEP)
    return [round(i * (n - VIEW) / k) for i in range(k + 1)]


def _edged(image, x0, y0):
    h, w = image.shape[:2]
    out = np.full((h + BAR, w + BAR, 3), DIM, np.uint8)
    out[BAR:, BAR:] = image
    font = cv2.FONT_HERSHEY_SIMPLEX
    for v in range(-(-x0 // 200) * 200, x0 + w, 200):
        u = BAR + v - x0
        cv2.line(out, (u, 20), (u, 26), INK, 1)
        cv2.putText(out, str(v), (u + 3, 17), font, .5, INK, 1, cv2.LINE_AA)
    for v in range(-(-y0 // 200) * 200, y0 + h - 60, 200):
        u = BAR + v - y0
        t = np.full((20, 60, 3), DIM, np.uint8)
        cv2.putText(t, str(v), (3, 15), font, .5, INK, 1, cv2.LINE_AA)
        out[u:u + 60, 0:20] = np.rot90(t)
        cv2.line(out, (20, u), (26, u), INK, 1)
    return out


# ---- the answer ----

class Hunt:
    """`files`, the views to open one after another; `score(found)`, which says what was not seen."""

    def __init__(self, folder):
        self.folder = pathlib.Path(folder)
        self.files = sorted(self.folder.glob('view-*.png'))
        key = unseal(self.folder / 'key')
        self.planted, self.picture, self._size, self._views = len(key['faults']), key['picture'], key['size'], key['views']
        self._turned = bool(key['frame'] and key['frame']['turn'])

    def __repr__(self):
        lines = [f'hunt {self.folder.name}: {self._views} view{"s" * (self._views != 1)} of {self.picture}, every pixel at full '
                 'size, shadows two stops lighter. Views that would hold nothing but black are left out.']
        if self._turned:
            lines.append("  The numbers along the edges are the turned picture's own, not the master's: "
                         "S.where('frame', x, y) gives the master's.")
        if self.planted:
            lines += [f'  {self.planted} faults are hidden in this copy, and in no file. Open every view, write down each place '
                      'that looks wrong, and then:',
                      "  h.score([(x, y, 'what it is'), ...])     in another process: S.hunts[-1].score(...)"]
        return '\n'.join([*lines, '  open: ' + '\n        '.join(str(f) for f in self.files)])

    def score(self, found):
        """Say what the finder missed, by kind and strength.

        Arguments: `found`, a list of places (x, y) or (x, y, 'words'), read off the edges of the views; or a
          text or CSV file with such lines."""
        calls = _calls(found)
        key = unseal(self.folder / 'key')
        faults, frame = key['faults'], key['frame']
        corner = (0, 0)
        if frame and not frame['turn']:
            corner = (frame['crop'][0] - frame['margin'], frame['crop'][1] - frame['margin'])
        for f in faults:
            f['at'] = (f['x'] + corner[0], f['y'] + corner[1])
            f['reach'] = max(60, f['size'])
        pairs = sorted((float(np.hypot(x - f['at'][0], y - f['at'][1])), i, j) for i, f in enumerate(faults)
                       for j, (x, y, _) in enumerate(calls) if np.hypot(x - f['at'][0], y - f['at'][1]) <= f['reach'])
        hit, used = {}, {}
        for _, i, j in pairs:                       # one call finds one fault, and one fault is found once
            if i not in hit and j not in used:
                hit[i], used[j] = j, i
        near = {j for _, _, j in pairs}
        w, h = key['size']
        chance = sum(1 - (1 - np.pi * f['reach'] ** 2 / (w * h)) ** len(calls) for f in faults)
        result = Score()
        result.found, result.planted, result.calls = len(hit), len(faults), len(calls)
        result.missed = [{k: f[k] for k in ('kind', 'strength', 'at', 'size')} for i, f in enumerate(faults) if i not in hit]
        result.unexplained = [calls[j] for j in range(len(calls)) if j not in near]
        lines = [f'found {len(hit)} of {len(faults)} hidden faults, with {len(calls)} calls. '
                 f'Calls thrown at random would have hit {chance:.1f}.']
        kinds = list(dict.fromkeys(f['kind'] for f in faults))
        for kind in kinds:
            mine = [(f['strength'], i in hit) for i, f in enumerate(faults) if f['kind'] == kind]
            got = sum(ok for _, ok in mine)
            lines.append(f'  {kind}: {got} of {len(mine)}' + ('' if got == len(mine) else ', missed ' + ', '.join(
                s for s, ok in mine if not ok)) + ('   BLIND TO IT' if not got else ''))
        if result.missed:
            lines.append('  missed at: ' + '; '.join(f'{m["at"][0]}, {m["at"][1]} ({m["kind"]}, {m["strength"]})' for m in result.missed))
        files = []
        if result.missed:
            files.append(self._sheet([(m['at'], f'{m["kind"]}, {m["strength"]}') for m in result.missed], key, 'missed', corner, True))
            lines.append(f'  what they look like: {files[-1]}')
        if result.unexplained:
            files.append(self._sheet([((x, y), t or 'your call') for x, y, t in result.unexplained], key, 'yours', corner, False))
            lines.append(f'  {len(result.unexplained)} of your calls were not hidden by anybody. Each may be a real fault of the '
                         f'picture, or the animal. They are drawn from the finished file here: {files[-1]}')
        lines.append('  This speaks of hidden faults only. A clean hunt proves no clean picture.')
        result.files, result.said = files, '\n'.join(lines)
        n = 1 + len(list(self.folder.glob('score-*.json')))
        if n > 1:
            result.said += f'\n  This hunt was scored {n - 1} time{"s" if n > 2 else ""} before: its answer was known. Begin a new one.'
        ph.write(self.folder / f'score-{n}.json', {
            'found': result.found, 'of': result.planted, 'calls': calls, 'missed': result.missed,
            'unexplained': result.unexplained, 'by chance': round(chance, 2), 'when': time.strftime('%Y-%m-%d %H:%M')})
        print(result.said)
        return result

    def _sheet(self, places, key, name, corner, planted):
        """Small pieces at full size: of the copy for what was hidden, of the file itself for the finder's own calls."""
        from .develop import _image
        half = 90
        real = None if planted else _image(pathlib.Path(key['file']))
        tiles = []
        for (x, y), words in places[:48]:
            u, v = int(x - corner[0]), int(y - corner[1])
            if planted:
                c = self._from_views(u, v, half, corner)
            else:
                c = np.zeros((2 * half, 2 * half, 3), np.uint8)
                x0, y0 = max(0, u - half), max(0, v - half)
                part = real[y0:max(0, v + half), x0:max(0, u + half)]
                if part.size:
                    k = _light(part)
                    c[y0 - v + half:y0 - v + half + part.shape[0], x0 - u + half:x0 - u + half + part.shape[1]] = \
                        np.round(_curve(4 * k / (1 + 3 * k)) * 255)
            t = np.full((2 * half + 32, 2 * half + 6, 3), DIM, np.uint8)
            t[:2 * half, :2 * half] = c
            for i, line in enumerate((f'{x}, {y}', words[:28])):
                cv2.putText(t, line, (2, 2 * half + 13 + 14 * i), cv2.FONT_HERSHEY_SIMPLEX, .38, INK if i else AMBER, 1, cv2.LINE_AA)
            tiles.append(t)
        rows = [tiles[i:i + 8] for i in range(0, len(tiles), 8)]
        rows[-1] += [np.full_like(tiles[0], DIM)] * (8 - len(rows[-1])) if len(rows) > 1 else []
        n = 1 + len(list(self.folder.glob(f'{name}-*.png')))
        file = self.folder / f'{name}-{n}.png'
        save(file, np.vstack([np.hstack(r) for r in rows]))
        return file

    def _from_views(self, u, v, half, corner):
        w, h = self._size
        best, xs, ys = None, _steps(w), _steps(h)
        for j, y in enumerate(ys):
            for i, x in enumerate(xs):
                room = min(u - x, v - y, x + min(VIEW, w) - u, y + min(VIEW, h) - v)
                if best is None or room > best[0]:
                    best = room, j * len(xs) + i + 1, x, y
        _, n, x, y = best
        file = self.folder / f'view-{n:02d}.png'
        out = np.zeros((2 * half, 2 * half, 3), np.uint8)
        if file.is_file():
            a = cv2.imdecode(np.fromfile(file, np.uint8), cv2.IMREAD_COLOR)[BAR:, BAR:, ::-1]
            p, q = u - x, v - y
            x0, y0 = max(0, p - half), max(0, q - half)
            part = a[y0:q + half, x0:p + half]
            out[y0 - q + half:y0 - q + half + part.shape[0], x0 - p + half:x0 - p + half + part.shape[1]] = part
        return out


class Score:
    """`found` of `planted`, `calls`, `missed` (kind, strength, place), `unexplained`, `said`, `files`."""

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
    return json.loads(json.dumps(unseal(hunt.folder / 'key')))
