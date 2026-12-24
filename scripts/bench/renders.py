"""Every master of a photograph, what each was made from, and which to take."""
import json
import pathlib
import tomllib

import cv2
import numpy as np

from . import photograph as ph

# What a switch cures, in a photographer's words, and how much it counts when a master is recommended. The fields'
# own words are those of the recipe (step S2); the switch is what the notes of older renders hold.
CURES = {
    ('STREHL_GLINT_LAYER_RING', 'layer'): ("glint_ring='layer'", 'small glints stay thin, without a soft ring', 1),
    ('STREHL_PYRAMID_COARSE_EVIDENCE', 'relative-contrast'): ("haze='relative-contrast'", 'no grey haze over pits and hollows', 1),
    ('STREHL_SITE_HITS', 'reject'): ("strikes='reject'", 'no coloured dots that stood in one shot only', 1),
    # less than the others: on a mirror-like beetle it took still light for a bad pixel, 19 times in 104
    ('STREHL_HOT_SITES', 'stack'): ("hot_sites='stack'", 'no coloured dots that stand in every shot; on mirror-like skin it '
                                                          'can take a real glint for one', .5),
}
FOOLED = {'glint': 'the width of its small glints at half their height, in px. Fooled by a subject that is out of focus',
          'dots': 'lone bright pixels in a million. Fooled by real glints of one pixel',
          'veil': 'the light in its darkest hundredth against its middle. Fooled by a dark subject'}


def renders(S, *, at=None, zoom=3):
    """Lists every master of a photograph, what each was made from, and which one to take.

    When: There are four files of this beetle. Which one is the good one, and how was it made?
    Changes: nothing of the photograph. It never asks.
    Group: See
    Asked as: file, files, best master, newest, which version, versions of the merge, how was it made, made with,
        switches, settings used, old render, tiff, soft glints
    Arguments:
        S (a photograph): from stack(...).
        at (a list of x, y in pixels): the places of the sheet. Without it three small bright glints that it
            finds itself, for they tell the masters apart.
        zoom (times): how large a pixel is drawn on the sheet.
    Example:
        S = stack('made')
        r = renders(S)
        S.master = r.best.name                           # work on that one from here on
        r
    Gives: a table: .rows, each with .name, .file, .made_with, .cures, .cleared, .same_as, .numbers; .best, the row
        that it would take; .files, one sheet with the same places out of every master.
    Costs: each master is read once, and a short run of Strehl for each place on the sheet. Kept afterwards.
    Cannot: judge beauty. It counts what the switches are known to cure and says how its numbers are fooled: open
        the sheet. A master without a note reads MADE HOW: UNKNOWN; nothing is guessed. To look closer, use look.
    Near: look, stack, develop
    """
    rows = [Row(p, S) for p in sorted(S.renders, key=lambda p: -p.stat().st_mtime)]
    first = {}
    for r in sorted(rows, key=lambda r: r.made_with is None):   # of two alike the one that says how it was made leads
        r.same_as = first.get(r.sha)
        first.setdefault(r.sha, r)
    places = [tuple(p) for p in at] if at else _glints(S, 3)
    around = _glints(S, 40)
    for r in rows:
        r.numbers = _numbers(r, S, around)
    file = _sheet(rows, S, places, zoom)
    out = Renders(S, rows, [file], places)
    print(out)
    return out


class Row:
    """One master: `name`, `file`, `sha`, `made_with` (switches, None where unknown), `cures`, `cleared` (True,
    False, or None where nobody says), `engine`, `same_as`, `numbers`."""

    def __init__(self, file, S):
        self.file, self.name = file, ph.label(file, S)
        self.sha = ph.fingerprint(file)
        self.made_with = self.engine = self.cleared = self.same_as = self.why = None
        self.words, self.owed, self.numbers = [], [], {}
        self._read()
        self.cures = [CURES[i][1] for i in (self.made_with or {}).items() if i in CURES]
        self.worth = sum(CURES[i][2] for i in (self.made_with or {}).items() if i in CURES)

    def _read(self):
        toml = self.file.with_name(self.file.name + '.made.toml')
        run = self.file.with_name('run.json')
        if toml.is_file():
            try:
                note = tomllib.loads(toml.read_text('utf-8-sig'))
            except (tomllib.TOMLDecodeError, UnicodeDecodeError) as why:
                self.why = f'its note cannot be read ({why})'
                return
            if self._other(note.get('picture_sha256')):
                return
            self.made_with = {}
            self.owed = [str(o) for o in note.get('owed', [])]
            for o in self.owed:                     # "NAME = value: marks: words"
                name, _, rest = o.partition(' = ')
                self.made_with[name.strip()] = rest.split(':')[0].strip()
            self.made_with |= {k: str(v) for k, v in note.get('switches', {}).items()}
            self.cleared = not note.get('marks')
            self.engine = str(note.get('program_sha256', ''))[:12]
        elif run.is_file():
            try:
                note = json.loads(run.read_text('utf-8'))
            except ValueError as why:
                self.why = f'its note cannot be read ({why})'
                return
            if self._other(note.get('master_sha256') or note.get('master')) or not isinstance(note.get('set'), dict):
                self.why = self.why or 'its note does not say with what'
                return
            self.made_with = {k: str(v) for k, v in note['set'].items()}
            self.engine = str(note.get('exe_sha256', ''))[:12]
            if not note['set']:
                self.cleared = True
        else:
            self.why = 'no note lies beside it'
            return
        for text in self.file.parent.glob('*.txt'):
            if 'NOT CLEARED' in text.name.upper() or 'NOT YET CLEARED' in text.read_text('utf-8', errors='replace').upper():
                self.cleared = False

    def _other(self, sha):
        if str(sha).lower() == self.sha:
            return False
        self.why = 'the note beside it belongs to other pixels'
        return True

    @property
    def switches(self):
        """What it was made with, in words."""
        if self.made_with is None:
            return f'MADE HOW: UNKNOWN, for {self.why}'
        if not self.made_with:
            return "Strehl's defaults, no switch set"
        return ', '.join(CURES[i][0] if i in CURES else f'{i[0]}={i[1]}' for i in self.made_with.items())

    def __repr__(self):
        lines = [f'{self.name}: {self.switches}. {ph.age(self.file.stat().st_mtime)}.']
        if self.same_as:
            lines.append(f'  THE SAME PIXELS as {self.same_as.name}, another file.')
        if self.cures:
            lines.append('  Cures: ' + '; '.join(self.cures) + '.')
        if self.cleared is False:
            lines.append('  Not cleared: it may be used for this photograph, marked as such, never as a default.')
        n = self.numbers
        if n:
            lines.append(f'  Glints {n["glint"]:.1f} px wide, {n["dots"]:.0f} lone dots in a million, veil {n["veil"]:.2f}.')
        if self.engine:
            lines.append(f'  Program {self.engine}.')
        return '\n'.join(lines)


class Renders:
    """`rows`, `best`, `files`, `places`."""

    def __init__(self, S, rows, files, places):
        self.S, self.rows, self.files, self.places = S, rows, files, places
        known = [r for r in rows if r.made_with is not None and not r.same_as]
        self.best = max(known, key=lambda r: (r.worth, r.file.stat().st_mtime)) if known else None

    def __repr__(self):
        S = self.S
        lines = [f'{len(self.rows)} masters of {S.name}, the newest first. Now in use: {ph.label(S.master, S)}.']
        lines += ['  ' + line for r in self.rows for line in repr(r).split('\n')]
        if self.best is None:
            lines.append('  None says how it was made, so none is recommended. The sheet must tell.')
        else:
            lines.append(f'  TAKE {self.best.name}: it holds the most of what is known to help '
                         f'({len(self.best.cures)} of {len(CURES)} cures). S.master = {self.best.name!r}'
                         if self.best.worth else f'  No master holds a cure. The newest that says how it was made: {self.best.name}.')
        lines.append('  The numbers: ' + '; '.join(FOOLED.values()) + '.')
        lines.append('  The same places out of each, ' + ', '.join(f'{x}, {y}' for x, y in self.places) + ':')
        return '\n'.join([*lines, '  open: ' + '\n        '.join(str(f) for f in self.files)])


# ---- what tells them apart ----

def _glints(S, n):
    """Small bright spots that stand alone, far from one another, on the master in use."""
    file = S.folder / 'once' / f'glints-{ph.fingerprint(S.master)[:20]}-{n}.json'
    known = ph.read(file)
    if known is None:
        a, (W, H), k = S.light, S.size, 32
        w, h = W // k, H // k
        peak = np.empty((h, w), np.float32)
        middle = np.empty((h, w), np.float32)
        spot = np.empty((h, w), np.int32)
        for j in range(h):
            t = np.asarray(a[j * k:j * k + k, :w * k]).max(2).reshape(k, w, k).transpose(1, 0, 2).reshape(w, -1)
            spot[j], peak[j], middle[j] = t.argmax(1), t.max(1), np.median(t, 1)
        score = np.where(peak > max(.05, float(np.percentile(peak, 90))), peak / np.maximum(middle, .004), 0)
        score[[0, -1]] = 0
        score[:, [0, -1]] = 0
        apart = max(4, min(w, h) / (4 if n < 9 else 14))
        known = []
        for i in np.argsort(-score, axis=None)[:20000]:
            j, q = np.unravel_index(i, score.shape)
            if score[j, q] <= 0 or len(known) == n:
                break
            if all((q - u) ** 2 + (j - v) ** 2 >= apart ** 2 for _, _, u, v in known):
                known.append((int(q * k + spot[j, q] % k), int(j * k + spot[j, q] // k), int(q), int(j)))
        known = [(x, y) for x, y, _, _ in known] or [(W // 2, H // 2)]
        ph.write(file, known)
    return [tuple(p) for p in known]


def _numbers(row, S, places):
    note = S.folder / 'once' / f'numbers-{row.sha[:20]}-{ph.digest(places)}.json'
    known = ph.read(note)
    if known is None:
        lying = ph.opened(row.file)
        up = np.rot90(lying, S.turn)
        H, W = up.shape[:2]
        wide = []
        for x, y in places:
            if 16 <= x < W - 16 and 16 <= y < H - 16:
                t = np.asarray(up[y - 16:y + 17, x - 16:x + 17]).max(2)
                floor = float(np.median(t))
                half = floor + (float(t[12:21, 12:21].max()) - floor) / 2
                _, parts = cv2.connectedComponents((t > half).astype(np.uint8))
                j, i = np.unravel_index(np.argmax(np.where(np.hypot(*np.mgrid[-16:17, -16:17]) < 6, t, 0)), t.shape)
                wide.append(2 * (float((parts == parts[j, i]).sum()) / np.pi) ** .5)
        dots, seen, some = 0, 0, []
        for y in range(1, lying.shape[0] - 129, 512):          # a quarter of the rows is enough to count
            t = np.array(lying[y - 1:y + 129]).max(2)
            ring = cv2.dilate(t, np.array([[1, 1, 1], [1, 0, 1], [1, 1, 1]], np.uint8))
            dots += int(((t > 4 * ring) & (t > .01))[1:-1].sum())
            seen += t[1:-1].size
            some.append(t[1:-1:4, ::4].ravel())
        some = np.concatenate(some)
        lit = some[some > max(.003, 4 * float(np.percentile(some, 5)))]
        known = {'glint': float(np.median(wide)) if wide else 0., 'dots': 1e6 * dots / max(1, seen),
                 'veil': float(np.percentile(lit, 1) / np.median(lit)) if lit.size else 0.}
        ph.write(note, known)
    return known


def _sheet(rows, S, places, zoom):
    from .develop import Picture
    from .look import BAR, GAP, PAGE, Shown, _looks, _pages, _shown, _tile
    rows = [r for r in rows if not r.same_as]
    edge = max(60, min(int((PAGE / min(len(rows), 6) - GAP - BAR) // zoom), 420 // zoom, *S.size))
    tiles = []
    for place in places:
        line = []
        for r in rows:
            s = Shown(Picture(S, None, master=str(r.file)))
            values, rect, _ = s.crop(place, edge)
            image = _shown(values, s, 0, None, None).repeat(zoom, 0).repeat(zoom, 1)
            line.append(_tile(image, rect, 1 / zoom, r.name, 'MADE HOW: UNKNOWN' if r.made_with is None else
                              f'{len(r.cures)} cure{"s" * (len(r.cures) > 1)}' if r.cures else 'no switch'))
        tiles.append(line)
    return pathlib.Path(_pages(tiles, _looks(S))[0])
