"""The photograph's own steps, each with its picture, and as sheets that a page can lay. No call lives here: `S.steps()` hands them out.

What a picture is at one step, or without some, the history itself says, and nothing here reckons it. Its file is copied to a scratch
folder, as far as the line that is asked for; what is to be left out besides is taken back there by the program that `undo` asks,
signed as `undo` signs; and what then stands is developed. The photograph's own files are only read. So a step of the person's is
seen, for a history can be read up to any line, and no agent switches it off, not in a copy either.
"""
import hashlib
import json
import pathlib
import shutil
import tempfile
import types
import warnings

import numpy as np

from . import closed
from . import photograph as ph

SHOWS = ('did', 'after', 'mask')
FIRST = 'before the steps'                          # the name of the first sheet
NONE_KEPT = 'nobody keeps the steps of this photograph. STREHL_EDIT_HISTORY=on does, from the next step on'


class Step:
    """One step that is on, as S.history() has it: `n`, `name`, `by`, `says`, `why`, `state`. And its pictures, each developed when it
    is first asked for: `before` and `after` it, the whole photograph upright in codes of 16 bits, and `mask`, where they differ."""

    _called = 'step'

    def __init__(self, S, row):
        self.S, self.row = S, row
        self.n, self.name, self.by, self.says, self.why, self.state = row.n, row.name, row.by, row.says, row.why, row.state

    @property
    def after(self):
        return picture(self.S, {'upto': self.n}).whole()

    @property
    def before(self):
        return picture(self.S, {'upto': self.n - 1}).whole()

    @property
    def mask(self):
        a, b = self.before, self.after
        return np.concatenate([(np.asarray(a[y:y + 256]) != np.asarray(b[y:y + 256])).any(-1) for y in range(0, len(a), 256)])

    def __repr__(self):
        return repr(self.row)


class Leaf:
    """What one sheet of a page shows: some steps, or all that stands before them. `ns`, their numbers; `upto`, the last line that it
    knows of; `person`, whether one of them is not an agent's, so that no agent switches it off; `render`, of a sheet that a merge
    made: which."""

    _called = 'step'

    def __init__(self, S, name, rows=(), upto=0, says='', show='did', render=None):
        self.S, self.name, self.upto, self.says, self.show, self.render = S, name, upto, says, show, render
        self.ns = [r.n for r in rows]
        self.by = ' and '.join(dict.fromkeys(r.by for r in rows))
        self.why = '; '.join(r.why for r in rows if r.why)
        self.person = any(r.all['by']['kind'] != 'agent' for r in rows)
        self.marks = list(dict.fromkeys(m for r in rows for m in r.all.get('marks') or []))

    def of(self):
        """As a page keeps it."""
        return {'of': 'step', 'n': self.ns[0] if self.ns else 0, 'ns': self.ns, 'upto': self.upto, 'by': self.by, 'says': self.says,
                'show': self.show, 'person': self.person, 'marks': self.marks} | ({'render': self.render} if self.render else {})


class Steps(list):
    """The steps of a photograph that are on, in order. `.sheets` are what a page lays of them, the lowest first; `.left`, what is
    on and has no sheet, and why; `.noticed`, what the history says of itself."""

    def __init__(self, rows, sheets, left=(), noticed=()):
        super().__init__(rows)
        self.sheets, self.left, self.noticed = list(sheets), list(left), list(noticed)

    def __repr__(self):
        return '\n'.join([*(map(repr, self) if self else ['No step is on.']), *(f'  No sheet on a page: {why}.' for why in self.left),
                          *(f'  Look: {why}.' for why in self.noticed)])


# ---- the history, read -------------------------------------------------------------------------------------

def _files(S):
    from . import history
    from .laid import history_of
    edits = pathlib.Path(history._edits(S))
    file = history_of(edits)
    spare = file.with_name(file.stem + '.spare.jsonl') if file.suffix == '.jsonl' else file.with_name(file.name + '-spare')
    return edits, file, spare


def _stamp(S):
    return [(p.name, p.stat().st_mtime_ns, p.stat().st_size) for p in _files(S) if p.is_file()]


def _report(S):
    """What the history says, and its rows. Asked again only when a line came, or the settings were written. ValueError, in the history's
    own words, for one that cannot be read whole."""
    from . import history
    kept = S.__dict__.get('_steps_read')
    if kept is None or kept[0] != _stamp(S):
        try:
            got = history._ask(S, 'report')
        except FileNotFoundError:
            if any(p.is_file() for p in _files(S)[1:]):
                raise
            got = {'none': True}                    # no history, and no program that reads one: there is nothing to ask
        kept = S._steps_read = _stamp(S), got, history.History(got, True, S)       # the asking itself may have written a line
        S._without = {}
        beyond = {r.n for r in kept[2] if r.all.get('beyond_the_limit')}
        kept[1]['beyond'], kept[1]['steps_on'] = sorted(beyond), [n for n in got.get('steps_on', []) if n not in beyond]
    _, got, rows = kept
    if got.get('read_only'):
        raise ValueError(f'the steps of {S.name} cannot be shown: {history._way_out(history._plain(got["read_only"]))}. '
                         'S.history() shows what can be read')
    return got, rows                                # `steps_on` without those that lie beyond a limit of its person: `offered` has them not either


def _lines(S, upto):
    """The bytes of the history as far as one line."""
    file = next(p for p in _files(S)[1:] if p.is_file() and p.stat().st_size)
    out = []
    for text in file.read_bytes().split(b'\n'):
        try:
            n = json.loads(text)['n']
        except (ValueError, KeyError, TypeError):
            continue
        if upto is None or n <= upto:
            out.append(text)
    return b'\n'.join(_of_no_place(out)) + b'\n'


def _of_no_place(lines):
    """The same lines for a copy that is only asked. The history of a photograph without a settings file says at which place it was begun, and
    refuses to be undone anywhere else, in a copy too. There the place is left out, and each line's check and the next line's `prev` are made
    anew. The history itself was asked before: one that lies in a wrong place is refused as it was. Spoilt lines stay, for the program to say so."""
    checked = lambda body: hashlib.sha256(body).hexdigest()[:16].encode()
    out, now = [], {}
    for text in lines:
        line = json.loads(text)
        body, mark, check = text.rpartition(b',"check":"')
        placed = isinstance(line.get('whose'), dict) and line['whose'].get('place')
        if not placed and line.get('prev') not in now:
            out.append(text)
            continue
        if not mark or check != checked(body) + b'"}':
            return lines
        if placed:
            del line['whose']['place']
        line['prev'] = now.get(line.get('prev'), line.get('prev'))
        old = line.pop('check')
        body = json.dumps({k: v for k, v in line.items() if v is not None}, ensure_ascii=False, separators=(',', ':')).encode()[:-1]
        new = checked(body)
        if not line.get('stood'):                   # a line that was cut for good is named by the check that it had
            now[old] = new.decode()
        out.append(body + b',"check":"' + new + b'"}')
    return out


def settings(S, upto=None, without=()):
    """The settings with the steps up to line `upto` that are on now, and not those of `without`. The photograph is not touched. What `undo`
    refuses is refused, in its words. LookupError: the history has no such state that can be read."""
    from . import history
    got, rows = _report(S)
    if got.get('none'):
        from .develop import persons
        return persons(S)
    on = got['steps_on']
    want = [n for n in on if (upto is None or n <= upto) and n not in without]
    gone = [n for n in on if n in without and (upto is None or n <= upto)]
    kept = S.__dict__.setdefault('_without', {})
    key = tuple(want), tuple(gone)
    if key not in kept:
        S.__dict__.pop('_bar', None)
        if want + gone and max(want + gone) == on[-1] or not on:
            kept[key] = _state(S, None, want, gone)     # all of the history, and a refusal goes out as it is
        else:
            kept[key] = _state(S, upto, want) or _state(S, None, want)
            # No agent takes back a person's step, but the history can be read as far as the line before it.
            theirs = [r.n for r in rows if r.act == 'step' and r.all['by']['kind'] != 'agent' and r.n > max(want, default=0) and r.n not in want]
            if kept[key] is None and theirs:
                kept[key] = _state(S, min(theirs) - 1, want)
        if kept[key] is None:
            del kept[key]
            raise LookupError(f'the history of {S.name} has no picture that can be read with only {history._list(want) if want else "its beginning"}'
                              + _barred_by(S, rows))
    return json.loads(json.dumps(kept[key][0]))


def _barred_by(S, rows):
    """In words, the step that would have to be taken back to see what stood before, and what is in its way: a hold, most often."""
    n, why = S.__dict__.get('_bar') or (None, '')
    if n is None:
        return ''
    name = next((f', {r.name},' for r in rows if r.n == n and r.name), '')
    return (f'. To see that, step {n}{name} is taken back on a copy, and the history refuses that: {why.rstrip(".")}. Nothing is wrong with the '
            'photograph, and nothing was changed. S.history() lists its steps, holds and limits')


def late(S, without):
    """The layers that would still show what was there before, if these steps were taken back: as `undo` says it."""
    from . import history
    if not without:
        return []
    _still(S, None, without)
    on = _report(S)[0]['steps_on']
    key = tuple(n for n in on if n not in without), tuple(n for n in on if n in without)
    return [history._late(n, of) for n, of in S._without[key][1]]


def _state(S, upto, want, said=()):
    """What stands in a copy of the history as far as one line, once all steps but those of `want` are taken back there, and which layers are
    out of date then. None where that cannot be had; for the steps in `said` the refusal goes out instead."""
    from . import history
    room = closed.folder(ph.home() / 'tmp')
    room.mkdir(parents=True, exist_ok=True)
    work = pathlib.Path(tempfile.mkdtemp(prefix='steps-', dir=room))
    try:
        edits = work / 'copy.strehl-edits.json'
        (work / 'copy.strehl-history.jsonl').write_bytes(_lines(S, upto))
        T = types.SimpleNamespace(name=S.name, settings_file=None, folder=work, author=S.author, size=S.size, turn=S.turn, _quiet=True)
        with warnings.catch_warnings():             # the picture does not lie beside the copy, and the history would say so
            warnings.simplefilter('ignore')
            asks = lambda what, **ask: history._ask(T, what, edits=str(edits), **ask)
            old = []
            for n in sorted(set(asks('report')['steps_on']) - set(want), reverse=True):
                try:
                    old = asks('undo', number=n, why='for a sheet of a page').get('out_of_date') or []
                except history.Refused as why:
                    if n in said:
                        raise
                    S.__dict__['_bar'] = max(S.__dict__.get('_bar', (n, '')), (n, str(why)))      # the newest that is in the way
                    return None
            if asks('report')['steps_on'] != want:
                return None
            got = asks('settings')['settings']
    finally:
        shutil.rmtree(work, ignore_errors=True)
    for word in ('crop', 'plate'):                  # where it is cut is S.frame's
        got.pop(word, None)
    return got, old


def _still(S, upto, without):
    """The settings of a sheet. A step that could be switched off once may be held by now: then the page says how it is put right."""
    from . import history
    try:
        return settings(S, upto, without)
    except history.Refused as why:
        raise history.Refused(f'{str(why).rstrip(".")}. This page has {history._list(without)} switched off since before that, and cannot be '
                              'drawn so any more. compose(S, its name, S.steps()) switches every step on again') from None


def barred(S, stands):
    """Why a page cannot be drawn with the steps that are off on it, in words, or None."""
    from . import history
    off = switched_off(stands)
    try:
        _ = off and _still(S, None, off)
    except history.Refused as why:
        return str(why)
    return None


def picture(S, of):
    """The photograph as a sheet has it."""
    from .develop import Picture
    return Picture(S, _still(S, of['upto'], of.get('without', ())), master=str(S._find(of['render'])) if of.get('render') else None, full=True)


# ---- what is handed out --------------------------------------------------------------------------------------

def of(S, show='did', merges=()):
    """What S.steps() says."""
    from . import history
    if show not in SHOWS:
        raise ValueError(f'show={show!r}: it is one of {", ".join(map(repr, SHOWS))}')
    got, rows = _report(S)
    if got.get('none'):
        noticed = [history._plain(n) for n in got.get('noticed') or []]
        first = Leaf(S, FIRST, says='the photograph as it stands', show='after')
        return Steps([], _merged(S, [first], merges, show), [NONE_KEPT], noticed)
    on = got['steps_on']
    by_n = {r.n: r for r in rows}
    lost = _lost(S, [by_n[n] for n in on])
    if lost:
        raise ValueError(f'the steps of {S.name} cannot be shown: the kept pixels of step {lost[0].n}, {lost[0].name or lost[0].says}, '
                         'are gone from beside its history')
    left, sheets, wait, units = [], [], [], {}
    for n in on:
        units.setdefault(by_n[n].all.get('group') or n, []).append(by_n[n])
    begun, before = None, 0                         # the line that the first sheet ends with; the last line that was seen
    for unit in sorted(units.values(), key=lambda u: u[-1].n):
        real = [r for r in unit if r.all.get('changes') and r.state != 'waits']
        left += [_no_sheet(r) for r in unit if r not in real]
        if real:
            wait += real
            if begun is None:
                begun = min(r.n for r in real) - 1
            if _readable(S, unit[-1].n):
                sheets.append((wait, unit[-1].n))
                wait = []
        before = unit[-1].n
    if wait:
        sheets.append((wait, on[-1]))               # all of it can always be read
    if begun is None:
        begun = on[-1] if on else 0
    if not _readable(S, begun):
        raise ValueError(f'the steps of {S.name} cannot be shown: what stood before the first of them cannot be read. {_why_not(S, begun)}')
    out, taken = [Leaf(S, FIRST, upto=begun, says='the merge, and what was set before the first of them', show='after')], {FIRST}
    for some, upto in sheets:
        some.sort(key=lambda r: r.n)
        names = list(dict.fromkeys(r.name or f'step {r.n}' for r in some))
        name = ' and '.join(names)
        if name in taken:
            name = f'{name}, step {some[0].n}'
        taken.add(name)
        out.append(Leaf(S, name, some, upto, '; '.join(dict.fromkeys(_told(r, by_n, on) for r in some)), show))
    limits = ' or '.join(str(r.n) for r in rows if r.act == 'limit' and r.state == 'on')
    left += [f'step {n}, {by_n[n].name or by_n[n].says}, by {by_n[n].by}, lies beyond the limit of line {limits}, which its person set, so no '
             'picture here has it' for n in got['beyond']]
    left += [f'line {r.n}, {r.says}: no step tells what it held, so it lies in the first sheet' for r in rows if r.act == 'cut']
    steps = [Step(S, by_n[n]) for n in on if by_n[n].act == 'step']
    return Steps(steps, _merged(S, out, merges, show), left, [*rows.noticed, *rows.late])


def _readable(S, upto):
    try:
        settings(S, upto)
    except LookupError:
        return False
    return True


def _why_not(S, upto):
    try:
        settings(S, upto)
    except LookupError as why:
        return str(why)


def _lost(S, rows):
    """Steps whose kept files are not there."""
    edits = _files(S)[0]
    end = '.strehl-edits.json'
    beside = edits.with_name(edits.name.removesuffix(end) + '.strehl-history') if edits.name.endswith(end) else edits.with_suffix('.history-files')
    return [r for r in rows if r.all.get('kind') == 'layer' and any(not (beside / f['sha256']).is_file() for f in r.all.get('files') or [])]


def _no_sheet(r):
    """Why a step that is on has none."""
    who = f'step {r.n}, {r.name or r.says}, by {r.by}'
    if r.state == 'waits':
        return f'{who}, waits: {r.because or "what it acts on is not there"}'
    kind = r.all.get('kind') or r.act
    if kind.startswith('merge'):
        return f'{who}: the photograph was merged again there, and every sheet shows the new merge'
    return f'{who}, is of the kind {kind!r} and sets nothing that Develop reads, so it has no pixels'


def _told(r, by_n, on):
    """What a step did, in a few words, and which later one set the same thing anew."""
    marks = r.all.get('marks') or []
    kind = 'a layer' if r.all.get('kind') == 'layer' else 'settings'
    anew = []
    for change in r.all['changes']:
        later = [n for n in on if n > r.n and any(c['at'] == change['at'] for c in by_n[n].all.get('changes') or [])]
        anew.append(later[0] if later else None)
    said = ', '.join([kind, *marks])
    if None not in anew:
        said += f', set anew by step {max(anew)}, of {by_n[max(anew)].by}'
    return said


def _merged(S, sheets, merges, show):
    """The renders of the photograph under its steps, in the order given, the master in use on top."""
    if not merges:
        return sheets
    import tifffile
    if isinstance(merges, str):
        raise TypeError("merges= takes a list: S.steps(merges=['the name of a render'])")
    files = [p for p in dict.fromkeys(S._find(str(m)) for m in merges) if p != S.master] + [S.master]
    for p in files:
        with tifffile.TiffFile(p) as t:
            size = t.pages[0].imagewidth, t.pages[0].imagelength
        if size != tuple(S.lying):
            raise ValueError(f'the render {ph.label(p, S)} has {size[0]} x {size[1]} pixels and {ph.label(S.master, S)} {S.lying[0]} x {S.lying[1]}: '
                             'they do not lie over each other')
    rows = [Leaf(S, f'merge: {ph.label(p, S)}', upto=sheets[0].upto, says=_switches(p), show=show if i else 'after', render=ph.label(p, S))
            for i, p in enumerate(files)]
    return rows + sheets[1:]


def _switches(master):
    """With which switches a render was made, by its own record."""
    note = ph.read(master.parent / 'run.json') or {}
    if note.get('master_sha256') != ph.fingerprint(master) or 'set' not in note:
        return 'nobody knows with which switches it was made: no record lies beside it'
    from . import _no_path
    return 'made with ' + (', '.join(f'{k}={_no_path(v)}' for k, v in note['set'].items()) or 'no switch of its own')


# ---- on a page -------------------------------------------------------------------------------------------

def is_step(p):
    return p.get('kind') == 'picture' and p['of']['of'] == 'step'


def switched_off(stands):
    """The steps that somebody switched off on a page. A sheet that the code merely names no more is not on the page, and takes nothing back."""
    return sorted({n for p in stands.values() if is_step(p) and str(p.get('off') or '').startswith('taken away') for n in p['of']['ns']})


def resolved(stands):
    """The sheets of steps on a page, each told which picture it shows (`of`) and which lies under it (`under`, None for the first). They lie
    in the order of the history, whatever z= says: a later step lies over an earlier one."""
    slots = [n for n, p in stands.items() if is_step(p)]
    if not slots:
        return stands
    off, render, below = switched_off(stands), None, None
    order = sorted(slots, key=lambda n: (stands[n]['of']['upto'], bool(stands[n]['of']['ns']), slots.index(n)))
    for name in order:
        p = stands[name]
        if p.get('off'):
            continue
        render = p['of'].get('render') or render
        its = {**p['of'], 'without': off, **({'render': render} if render else {})}
        if below is None and its['ns']:             # nothing of the pile lies under it: it shows what itself did
            below = its | {'upto': its['ns'][0] - 1}
        p['of'], p['under'], below = its, below, its
    rows = iter(order)
    return {name: stands[name] for name in (next(rows) if n in slots else n for n in stands)}


def refused(S, stands, before=()):
    """Why the steps that are switched off on a page cannot be: what the real undo would say. (the sheet, its words), or None. Of those that
    were off `before` nothing is asked: a hold that came later must not keep a page from being opened, and put right."""
    from . import history
    off = switched_off(stands)
    new = [n for n in off if n not in before]
    if not new:
        return None

    def told(some):
        try:
            settings(S, None, some)
        except history.Refused as why:
            return str(why)
        return None
    why = told(off)
    if why is None:
        return None
    sheets = [(name, set(p['of']['ns']) & set(new), p['of']) for name, p in stands.items() if is_step(p) and set(p['of']['ns']) & set(new)]
    if any(n in before for n in off) and told([n for n in off if n in before]):
        # What was off before is refused by now, whatever comes to it: so the new ones are asked by themselves.
        return next(((name, word) for name, some, _ in sheets if (word := told([n for n in off if n in some]))), None)
    for name, _, of in sheets:
        if of['person'] or len(off) == len(of['ns']):
            return name, why
    return sheets[0][0], why


def since(S, stands):
    """The steps that are on in the photograph and that no sheet of a page knows of."""
    top = max((p['of']['upto'] for p in stands.values() if is_step(p) and p['of']['ns']), default=None)
    if top is None:
        top = max((p['of']['upto'] for p in stands.values() if is_step(p)), default=None)
    if top is None:
        return []
    got, rows = _report(S)
    return [r for r in rows if r.n in got.get('steps_on', []) and r.n > top and r.all.get('changes')]


def needed(S, stands):
    """The pictures that the sheets of a page need and that are not on disk: how many, and how many bytes they take there."""
    need = {}
    for p in stands.values():
        if is_step(p) and not p.get('off'):
            for one in (p['of'], p.get('under')):
                q = one and picture(S, one)
                if q and not (q.folder / 'whole.tiff').is_file():
                    need[q.key] = q
    return len(need), len(need) * S.size[0] * S.size[1] * 6


def spoken(page, name, p):
    """What a sheet says of itself on the screen."""
    of, S = p['of'], page.S
    if of.get('render') and not of['ns']:
        return f'{name!r} is the merge {of["render"]}, {of["says"]}' + _share(page, p)
    if not of['ns']:
        return f'{name!r} shows the photograph as it stood before the sheets above it'
    on = set(_report(S)[0].get('steps_on', []))
    there = [n for n in of['ns'] if n in on]
    number = f'step{"s" if len(of["ns"]) > 1 else ""} {", ".join(map(str, of["ns"]))}, by {of["by"]}, {of["says"]}'
    if not there:
        return f'{name!r} was {number}. It is taken back in the photograph, and changes nothing here'
    return f'{name!r} is {number}{_share(page, p)}' + ('. No agent switches it off: ask its person' if of['person'] else '')


def _share(page, p):
    """How much of the picture a sheet changed, in words."""
    if not p.get('under'):
        return ''
    a, b = page._source(p['of']), page._source(p['under'])
    key = page.S.folder, laid_key(page.S, p['of']), laid_key(page.S, p['under'])
    kept = page.S.__dict__.setdefault('_shares', {})
    if key not in kept:
        many = sum(int((np.asarray(a.a[y:y + 256]) != np.asarray(b.a[y:y + 256])).any(-1).sum()) for y in range(0, a.high, 256))
        kept[key] = many / (a.high * a.wide)
    return f'. It changed {100 * kept[key]:.2g} in 100 of the pixels' if kept[key] else '. It did nothing: its picture is the one below'


def laid_key(S, of):
    from .laid import key
    return key(S, of)


def taken_over(page, why):
    """What `take_over` does."""
    from . import history
    S = page.S
    stands = page._stand(page._read())
    on = _report(S)[0].get('steps_on', [])
    off = [n for n in switched_off(stands) if n in on]
    if not off:
        print('No step of the photograph is switched off on this page. Nothing was done.')
        return []
    if since(S, stands):
        raise ValueError('the photograph has changed since this page was laid. Look again: compose(S, name, S.steps()). Nothing was taken back')
    told = refused(S, stands)
    if told:                                        # tried on a copy first: all or none
        raise history.Refused(f'{told[1]}. Nothing was taken back')
    lines = []
    try:
        for n in reversed(off):
            lines += history.undo(S, step=n, why=why or f'switched off on the page {page.name}').lines
    except Exception:
        for n in reversed(lines):                   # somebody came between: what went before comes back
            history.undo(S, step=n, why='not all of it could be taken over')
        if lines:
            print(f'Lines {", ".join(map(str, lines))} were written before one was refused, and are taken back again.')
        raise
    print(f'Taken back in the photograph: {history._list(off)}, by line{"s" if len(lines) > 1 else ""} {", ".join(map(str, lines))}. To bring all back: '
          + '; '.join(f'undo(S, step={n})' for n in reversed(lines)))
    return lines
