"""Every master of a photograph, what each was made from, and which to begin with."""
import json
import pathlib
import tomllib

import cv2
import numpy as np

from . import arrays, photograph as ph
from .help import call

# What a switch cures, in a photographer's words, and how much it counts when masters are put in order. The fields'
# own words are those of the recipe (step S2); the switch is what a record's rows and the notes of older renders hold.
CURES = {
    ('STREHL_GLINT_LAYER_RING', 'layer'): ("glint_ring='layer'", 'glints stay whole, without black pixels and square ends in them', 1),
    ('STREHL_PYRAMID_COARSE_EVIDENCE', 'relative-contrast'): ("haze='relative-contrast'", 'no grey haze over pits and hollows', 1),
    ('STREHL_SITE_HITS', 'reject'): ("strikes='reject'", 'no coloured dots that stood in one shot only', 1),
    # less than the others: on a mirror-like beetle it took still light for a bad pixel, 19 times in 104
    ('STREHL_HOT_SITES', 'stack'): ("hot_sites='stack'", 'no coloured dots that stand in every shot; on mirror-like skin it '
                                                          'can take a real glint for one', .5),
}
SWITCH = {words.split('=')[0]: name for (name, _), (words, _, _) in CURES.items()}      # a debt names the recipe's word


@call
def renders(S, *, at=None, zoom=3, stops=0):
    """Lists every master of a photograph, what each was made from, and which one to begin with.

    When: There are four files of this beetle. Which one is the good one, and how was it made?
    Changes: nothing of the photograph. It keeps its sheets in BENCH_STORE; delete them when you like. It never asks.
        The choice is yours: S.master = 'name' is remembered, and the next session begins with that master too.
    Group: See
    Asked as: file, files, best master, newest, which version, versions of the merge, how was it made, made with,
        switches, settings used, old render, tiff
    Arguments:
        S (a photograph): from stack(...).
        at (a list of x, y in pixels): the places of the sheet. Without it up to three, far apart, where the
            masters differ most, and before them up to three where the first two do.
        zoom (times): how large a pixel is drawn on the sheet.
        stops (stops): shows the sheets so much lighter.
    Example:
        S = stack('made')
        r = renders(S)
        look(S, at=r.between[0], zoom=4)                 # where the first two differ: look before you choose
        S.master = r.best.name                           # work on that one from here on, and in the next session
        r
    Gives: a table: .rows, each with .name, .file, .made_with, .cures, .marks, .cleared, .same_as; .best, the row
        to begin with, and .second; .between, the places where those two differ; .files, every sheet: the first two
        beside each other, then all masters. Two masters have one sheet. Masters with the same pixels are shown once.
        A master without a record is never .best or .second: where none has one, both are None.
    Costs: each master is read once whole, and a short run of Strehl for each place and master on a sheet: minutes for
        four large ones, without a word until it is done. What was read and made is kept.
    Cannot: say which is best. It counts what the switches are known to cure, by the record beside each master, and
        judges nothing by the pixels: a spoilt master with a good record would stand first, and of two that tie the
        newer file may. Nor does it know what a switch spoils. Open the sheets. A
        master without a record reads MADE HOW: UNKNOWN; nothing is guessed. To look closer, use look.
    Near: look, stack, develop
    """
    rows = [Row(p, S) for p in sorted(S.renders, key=lambda p: -p.stat().st_mtime)]
    first = {}
    for r in sorted(rows, key=lambda r: r.made_with is None):   # of two alike the one that says how it was made leads
        r.same_as = first.get(r.sha)
        first.setdefault(r.sha, r)
    out = Renders(S, rows, bool(at))
    alone = [r for r in rows if not r.same_as]
    out.places = [tuple(p) for p in at] if at else _apart(alone, S)
    pair = [out.best, out.second]
    if at or not out.second:
        out.between = out.places
    else:
        out.between = _apart(pair, S, small=True)
        if len(alone) > 2:
            out.files += _sheet(pair, S, out.between, zoom, stops)
        else:
            out.places = out.between
    out.files += _sheet(alone, S, out.places, zoom, stops)
    print(out)
    return out


class Row:
    """One master: `name`, `file`, `sha`, `made_with` (switches, None where unknown), `cures`, `marks` (what its record
    says against it), `cleared` (True only where a record says so, False where it holds a mark, None where nobody says),
    `engine`, `same_as`."""

    def __init__(self, file, S):
        self.file, self.name = file, ph.label(file, S)
        self.sha = ph.fingerprint(file)
        self.made_with = self.engine = self.cleared = self.same_as = self.why = None
        self.owed, self.marks = [], []
        self._read()
        origin = [m.upper() for m in arrays.of_files([file])]                    # the picture itself says it, with or without its record
        if origin:
            self.marks, self.cleared = sorted({*self.marks, *origin}), False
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
            self._record(note)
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
                self.marks = sorted({*self.marks, 'NOT CLEARED'})
                self.cleared = False

    def _record(self, note):
        """What the engine wrote beside its master. A debt may stand in `marks`, in a line of `owed` or in a switch's own
        row, and the oldest records have no `marks`: each of the three counts (recipe-run.rs, `marks_and_debts`)."""
        self.owed, rows = [str(o) for o in note.get('owed', [])], note.get('switch', [])
        self.made_with = {str(r.get('name')): str(r.get('value')) for r in rows
                          if not {'default', 'machine'} & {str(m) for m in r.get('marks', [])}}
        marks = {str(m) for r in [note, *rows] for m in r.get('marks', [])}
        for line in self.owed:                      # "strikes = reject: NOT CLEARED, NOT TIMED: words", or "--option=x: ..."
            what, _, rest = line.partition(': ')
            name, _, value = what.partition(' = ') if ' = ' in what else what.partition('=')
            self.made_with[SWITCH.get(name.strip(), name.strip())] = value.strip()
            marks |= {m.strip() for m in rest.partition(': ')[0].split(',')}
        self.marks = sorted(m for m in marks if m and m == m.upper())      # a debt is a mark in capitals
        self.cleared = not self.marks and not self.owed
        self.engine = str(note.get('program_sha256', ''))[:12]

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
            lines.append(f'  Not cleared: its record says {", ".join(self.marks) or "that checks are owed"}. It may be used for this photograph, '
                         'marked as such, never as a default.')
        elif self.cleared is None and self.made_with:
            lines += _register(self.made_with) or ['  Nobody says whether that was cleared.']
        if self.engine:
            lines.append(f'  Program {self.engine}.')
        return '\n'.join(lines)


def _register(made_with):
    """What the engine's own list of switches says today of those that a master was made with: one line for each that is
    not cleared. Nothing where the list is not at hand."""
    try:
        known = tomllib.loads((pathlib.Path(__file__).resolve().parents[2] / 'shelf/switches.toml').read_text('utf-8'))
    except OSError:
        return []
    word = {'not-cleared': 'not cleared', 'refused': 'refused as a default', 'experiment': 'an experiment', 'not-timed': 'not timed'}
    rows = [(i, known.get(i[0], {})) for i in made_with.items()]
    called = lambda i: CURES[i][0] if i in CURES else i[0]
    return [f'  The list of switches says today: {called(i)} is {word[r["rung"]]}'
            + (f'; read {r["record"]}' if r.get('record') else '') + '.'
            for i, r in rows if r.get('rung') in word and i[1] != str(r.get('default'))] + [
            f'  Nobody says whether {called(i)} was cleared.' for i, r in rows if not r]


class Renders:
    """`rows`, `best` and `second`, the two to begin with, `between`, where those two differ, `places`, where all do,
    and `files`, every sheet."""

    def __init__(self, S, rows, yours=False):
        self.S, self.rows, self.files, self.places, self.between, self.yours = S, rows, [], [], [], yours
        known = sorted((r for r in rows if r.made_with is not None and not r.same_as),
                       key=lambda r: (len(r.cures), r.worth, r.file.stat().st_mtime), reverse=True)
        self.best, self.second = [*known, None, None][:2]
        self.ties = [r for r in known[1:] if len(r.cures) == len(self.best.cures)] if known else []

    @property
    def shown(self):
        """What the last sheet shows, in words."""
        many = len([r for r in self.rows if not r.same_as]) > 1
        return ('All of them' if many else 'It') + (', at your places' if self.yours else ', where they differ most' if many else
                                                    ' alone, at bright glints')

    def __repr__(self):
        S, best = self.S, self.best
        where = lambda places: ', then '.join(f'{x}, {y}' for x, y in places)
        lines = [f'{len(self.rows)} masters of {S.name}, the newest first. Now in use: {ph.label(S.master, S)}.']
        lines += ['  ' + line for r in self.rows for line in repr(r).split('\n')]
        if best is None:
            lines.append('  None says how it was made, so none stands first. The sheet must tell.')
        else:
            holds = f'its record names {len(best.cures)} of {len(CURES)} known cures' if best.cures else 'no record names a cure'
            newest = ' A tie goes to the cure that counts for more, then to the newer file, which says nothing of the picture.' if self.ties else ''
            rest = ', '.join(r.name for r in self.ties)
            rest = f'; {rest} {"tie" if len(self.ties) > 1 else "ties"} with it' if rest else \
                f'; the next, {self.second.name}, has {len(self.second.cures)}' if self.second else ''
            lines.append(f'  Begin with {best.name}: {holds}, not measured{rest}.{newest} Open the sheets, then S.master = '
                         f'{best.name!r} or the other. That is remembered between sessions.')
        if self.second and self.between != self.places:
            lines.append(f'  {best.name} beside {self.second.name}, where those two differ most, {where(self.between)}:')
            lines.append(f'  open: {self.files[0]}')
        more = self.files[1:] if self.between != self.places else self.files
        lines.append(f'  {self.shown}, {where(self.places)}:')
        return '\n'.join([*lines, '  open: ' + '\n        '.join(str(f) for f in more)])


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


def _apart(rows, S, n=3, small=False):
    """The places where the masters differ most, far from one another; with one master alone, its glints. `small` counts
    the strongest 3 x 3 px of a place and not its mean: a dot tells two good masters apart, and no mean shows it. There a
    place in the ground is developed first, three of them at most, and left out if both masters show the same black."""
    if len(rows) < 2 or len({tuple(ph.opened(r.file).shape) for r in rows}) > 1:
        return _glints(S, n)
    floor = 0.
    if small:
        from .develop import plain
        key = plain(S).recipe().get('backdrop') or {}
        floor = key.get('pedestal', 0) + 4 * key['threshold'] if key.get('key') == 'ground' else 0.
    file = S.folder / 'once' / f'apart-{ph.digest([r.sha for r in rows], S.turn, n, floor, 'ground seen')}.json'
    known = ph.read(file)
    if known is None:
        up, k = [np.rot90(ph.opened(r.file), S.turn) for r in rows], 32
        h, w = (v // k for v in up[0].shape[:2])
        score, ground = np.zeros((h, w), np.float32), np.zeros((h, w), bool)
        for j in range(h):                          # roots of the light, for the eye sees those
            t = [np.sqrt(np.clip(a[j * k:j * k + k, :w * k], 0, 1)) for a in up]
            d = (np.maximum.reduce(t) - np.minimum.reduce(t)).max(2)
            score[j] = cv2.blur(d, (3, 3)).reshape(k, w, k).max((0, 2)) if small else d.reshape(k, w, k).mean((0, 2))
            if floor:
                light = np.maximum.reduce(t).max(2).reshape(k, w, k).transpose(1, 0, 2).reshape(w, -1)
                ground[j] = np.median(light, 1) <= np.sqrt(floor)
        known, tries = [], 3
        for i in np.argsort(-score, axis=None):
            j, q = (int(v) for v in np.unravel_index(i, score.shape))
            if score[j, q] <= 0 or len(known) == n:
                break
            if all((q - u) ** 2 + (j - v) ** 2 >= (min(w, h) / 4) ** 2 for u, v in known):
                if ground[j, q]:
                    tries -= 1
                    if tries < 0 or not _shows(rows, S, (q * k + k // 2, j * k + k // 2)):
                        continue
                known.append((q, j))
        known = [(q * k + k // 2, j * k + k // 2) for q, j in known] or [list(p) for p in _glints(S, n)]
        ph.write(file, known)
    return [tuple(p) for p in known]


def _shows(rows, S, place):
    """Whether the developed pictures of the masters differ here by more than 8 of 255."""
    from .develop import Picture
    from .look import Shown
    seen = [Shown(Picture(S, None, master=str(r.file))).crop(place, 60)[0] for r in rows]
    seen = [cv2.blur(v.astype(np.float32) * 255 / np.iinfo(v.dtype).max, (3, 3)) for v in seen]
    return bool((np.maximum.reduce(seen) - np.minimum.reduce(seen)).max() > 8)


def _sheet(rows, S, places, zoom, stops):
    from .develop import Picture
    from .look import BAR, GAP, PAGE, Shown, _looks, _pages, _shown, _tile
    edge = max(60, min(int((PAGE / min(len(rows), 6) - GAP - BAR) // zoom), 420 // zoom, *S.size))
    tiles = []
    for place in places:
        line = []
        for r in rows:
            s = Shown(Picture(S, None, master=str(r.file)))
            values, rect, _ = s.crop(place, edge)
            image = _shown(values, s, stops, None, None).repeat(zoom, 0).repeat(zoom, 1)
            line.append(_tile(image, rect, 1 / zoom, r.name, 'MADE HOW: UNKNOWN' if r.made_with is None else
                              f'{len(r.cures)} cure{"s" * (len(r.cures) > 1)}' if r.cures else 'no cure named'))
        tiles.append(line)
    return _pages(tiles, _looks(S))
