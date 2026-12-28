"""arms: one opened place merged under several named sets of switches, each kept and used again.

An arm is one such merge. The question "which switch, and what does it cost" needs the same place under many sets, and every lane that
asked it wrote the same loop: name, recipe, turn on the card, file, hash. The record is `experiments/agent-toolbox-build/arms`."""
import difflib
import json
import os
import pathlib
import re
import shutil
import tempfile

import numpy as np

from . import STAGES, Folded, NotTold, _aloud, _chosen_planes, _environment, _Lazy, _other, _program, _run, _sha, _whose
from . import closed, fold
from . import pace as _pace
from . import whole as _reads
from .finish import Finish, finish
from .help import call

FORM = 1
NEED = 14                       # GB that must be free before an arm is made; BENCH_NEED_GB names another figure
WORDS = ('planes', 'without')   # what a set may hold beside switches
HAZE, HULL = 'STREHL_PYRAMID_COARSE_EVIDENCE', 'STREHL_HULL'
COARSE, POOLED, LEAST = 'STREHL_PYRAMID_MEAN_COARSE', 'STREHL_PYRAMID_POOLED_EVIDENCE', 'STREHL_PYRAMID_SIGNIFICANCE'
OFF = ('', '0', 'off', 'false')
# What `strehl window` folds a kept window under, what it finishes one under, and what only its --alone takes: FOLDABLE, AFTER and MEASURES of
# its source. The register does not say so. A test holds the three against that source, and against the program.
FOLDS = tuple('STREHL_' + n for n in (
    'BAND_NOISE_SCALE ENERGY_LOO ENSEMBLE_N_REF GATE_FLOOR GREEN_PAIR_LIFT HULL NOISE_UNIT_MIN PYRAMID_COARSE_EVIDENCE PYRAMID_COARSE_EVIDENCE_CONTRAST '
    'PYRAMID_COARSE_EVIDENCE_FINEST PYRAMID_ENSEMBLE PYRAMID_MEAN_COARSE PYRAMID_ONE_EXPOSURE PYRAMID_PITS PYRAMID_POOLED_EVIDENCE '
    'PYRAMID_POOLED_RATIO PYRAMID_SIGNIFICANCE SITE_LIFT SITE_LIFT_DETAIL').split())
FINISHES = tuple('STREHL_' + n for n in (
    'GLINT_LAYER GLINT_LAYER_RING GLINT_LAYER_RIM GLINT_LAYER_SPARE GLINT_LAYER_BRIGHT GLINT_LAYER_CONSERVE GLINT_LAYER_CORE GLINT_LAYER_CORE_TEST '
    'GLINT_LAYER_POWER GLINT_LAYER_RADIUS GLINT_LAYER_RESTORE GLINT_LAYER_RING_SIGMA GLINT_LAYER_SPLIT_CAP RESTORE_GLINTS RESTORE_GLINTS_CAP '
    'RESTORE_NOISE_GATE RESTORE_NOISE_GATE_SIGMA RESTORE_FROM').split())
ALONE = ('STREHL_DETAIL', 'STREHL_OPTICAL_RESTORE_CUTOFF', 'STREHL_OPTICAL_RESTORE_SIGMA', 'STREHL_RESTORE_CLIP', 'STREHL_RESTORE_TILES')
# Of the 59 other switches of the merge, those that a new window does not show either: {name: (kind, why, in words)}. For the rest nothing in the
# engine's source speaks against a new window, and none was filled. A test holds these against that source too.
_BY_RECIPE = 'render.fold(stack, recipe=FILE) shows it, with arguments = ["--merge", "estimator", "--srgb"] under [engine] in the file'
_PYRAMID = 'window(...) and render.fold(..., switches={...}) ask for --merge pyramid,'
ELSEWHERE = {
    'STREHL_FUSION': ('refused', 'The engine keeps no window under it. render.fold shows it on a whole stack'),
    'STREHL_TEMPORAL_ENERGY': ('refused', 'The engine keeps no window under it. render.fold shows it on a whole stack, with a program that was built with it'),
    **dict.fromkeys(('STREHL_FUSION_COARSE', 'STREHL_FUSION_PRIOR_CAP', 'STREHL_FUSION_WIDTH'), (
        'refused', 'It works only beside STREHL_FUSION, and the engine keeps no window under that. render.fold shows the two on a whole stack')),
    'STREHL_MERGE': ('other merge', f'{_PYRAMID} and that wins over it, so a new window would show nothing of it. {_BY_RECIPE}'),
    **dict.fromkeys(('STREHL_' + n for n in ('ACUITY EDGE_AWARE EDGE_CONF EDGE_FEATHER EDGE_TAU FIX_HALO FIX_HALO_DELTA PHOTOMETRIC ROBUST_ELECTION SOFT_GATE '
                                             'VEIL VEIL_DISPERSION VEIL_FLOOR VEIL_MARGIN WINDOW_RADIUS').split()), (
        'other merge', f'Only the estimator reads it, the other merge. {_PYRAMID} so a new window would show nothing of it. {_BY_RECIPE}')),
    'STREHL_WEIGHT_MATH': ('dropped', 'window(stack, switches={...}) fills a new one under it, and its .whole is merged so, but every fold of it, arms too, drops '
                           'the switch. render.fold shows it on a whole stack'),
    **dict.fromkeys(('STREHL_LIGHTING_DUMP_GROUPS', 'STREHL_LIGHTING_FROM_DUMP'), (
        'other command', 'It is of another command, strehl session stack: neither a window nor render.fold reads it'))}
THERE = re.compile(r'os error (?:17|80|183)\b')             # the file is there already: all that the program asks before it had passed


class Arm(Folded):
    """A merge as `fold` gives it, that was kept. It holds `light`, what `fold` says of it, and the calls take it as they take a
    merge. Which plane won and where the noise gate stood is not kept: fold(w, recipe) tells it."""

    @property
    def chosen(self):
        """Not kept with an arm: fold(w, recipe) gives it."""
        raise NotTold('an arm keeps its light, and not where the noise gate stood: fold(w, recipe) gives .chosen')


class Arms(dict):
    """The arms of one place: {name: merge}, or {name: finished place} with finished=True, in the order asked. drawing, price and
    sheet take the whole of it as they take a dict. `recipes`: {name: every switch it was made under}. `folders`: {name: where it lies}.
    `made`: the names that were made now; the others were kept before. `program`: the hash of the program that made them.
    `moved`: {name: (the share of the pixels of which a colour parts from the first arm's by over 2 % and 1 DN, the most, its x, y)}. An arm that
    moved nothing is told in print: its switches did nothing at this place."""

    def __init__(self, w, program):
        super().__init__()
        self._w, self.program, self.recipes, self.folders, self.made, self._words = w, program, {}, {}, [], {}

    @property
    def moved(self):
        """{name: (share of the pixels that parted from the first arm, the most in any colour, its x, y)}, sensor steps; of finished places
        in the light of the master, times 65535."""
        out, first = {}, None
        for name, a in self.items():
            g = np.asarray(a.light, np.float32) * (65535 if isinstance(a, Finish) else 1)
            if first is None:
                first = g
                continue
            d = g - first
            i, j, q = np.unravel_index(np.abs(d).argmax(), d.shape)
            out[name] = float((np.abs(d) > np.maximum(1, .02 * np.abs(first))).any(-1).mean()), float(d[i, j, q]), self._w.where(i, j)
        return out

    def __repr__(self):
        (h, w), moved = self._w.shape, self.moved
        kind = 'finished places' if any(isinstance(a, Finish) for a in self.values()) else 'merges'
        out = [f'{len(self)} arms, {kind} of {w} x {h} pixels at {self._w.where(0, 0)}, by the program {self.program[:12]}.']
        for name in self:
            out.append(f'  {name}: {self._words[name]}' + ('' if name in self.made else '. Kept before'))
            if name in moved:
                share, most, at = moved[name]
                out.append(f'      THE SAME LIGHT AS {next(iter(self))!r}: its switches did nothing here' if not most else
                           f'      parts from {next(iter(self))!r} in {share:.1%} of the pixels, the most {most:+.0f} at {at[0]}, {at[1]}')
        return '\n'.join(out)


def _together(recipe, on):
    """What the program refuses at the fold itself, after it has read the planes, or answers with a crash: said here before. Each line was
    seen on the made stack."""
    get = lambda name: recipe.get(name, '').strip().lower()
    haze, card = get(HAZE).startswith('relative'), on == 'card'
    out = []
    for name, value, bad in ((HULL, 'per-level', get(HULL) == 'per-level'), (POOLED, get(POOLED), POOLED in recipe and get(POOLED) in OFF),
                             (LEAST, get(LEAST), get(LEAST) not in OFF)):
        if bad and haze:
            out.append(f'{name}={value} and the haze switch, {HAZE}={recipe[HAZE]}, do not go together: take one of them out')
        elif bad and card:
            out.append(f"{name}={value}: the card cannot merge under it. Ask for on='processor'")
    if haze and get(COARSE) not in OFF:
        out.append(f'{COARSE}={recipe[COARSE]} averages the coarsest sizes, and the haze switch, {HAZE}={recipe[HAZE]}, judges them: '
                   'they do not go together. Take one of them out')
    return out


def _value(name, value, known):
    """What is wrong with a value, by the tree's own list of switches; None where the list does not say."""
    about = known.get(name) or {}
    if value in about.get('values', ()) or about.get('form') in ('text', 'path', 'numbers') or not about:
        return None
    takes = [*about.get('values', ())]
    if about.get('form') in ('number', 'int'):
        low, high = about.get('range', (float('-inf'), float('inf')))
        try:
            if low <= (int if about['form'] == 'int' else float)(value) <= high:
                return None
        except ValueError:
            pass
        takes.append(f'a number from {low:g} to {high:g}')
    return f'{name}={value}: it takes {" or ".join(map(str, takes))}' if takes else None


def _set(w, name, asked, finished):
    """(recipe, planes, without) of one set, or ValueError."""
    if asked is None:
        asked = {}
    if not isinstance(asked, dict):
        raise ValueError(f'a set is a dict of switches, such as {{"{HAZE}": "relative-contrast"}}, not {type(asked).__name__}')
    recipe, more = dict(w.recipe), {k: asked.get(k) for k in WORDS}
    for k, v in asked.items():
        if k in WORDS:
            continue
        if not str(k).startswith('STREHL_'):
            close = difflib.get_close_matches(str(k), WORDS, 1)
            raise ValueError(f'{k!r} is no switch, whose name begins with STREHL_, and none of the words {" and ".join(WORDS)}'
                             + (f'. Is it {close[0]!r}?' if close else ''))
        if v is None:
            recipe.pop(k, None)
        else:
            recipe[k] = v
    closed.switches(recipe)
    if more['without'] == 'restoration' and not finished:
        raise ValueError("'without': 'restoration' is of the finished picture: add finished=True")
    if more['without'] not in (None, 'restoration', *STAGES):
        raise ValueError(f"'without': {more['without']!r} is no part of a merge. It is one of {', '.join(STAGES)}, or with finished=True restoration")
    chosen = _chosen_planes(w, more['planes'])
    planes = None if len(chosen) == len(w.numbers) else [w.numbers[k] for k in chosen]
    return recipe, planes, more['without']


def _program_says(w, program, recipe, on, finished, camera, filled_by, measured, without):
    """The program's own word on a set, before it reads a plane: it is asked to write where a file stands, and that is the last thing
    that it looks at. None where it takes the set."""
    room = pathlib.Path(tempfile.mkdtemp(prefix='ask-', dir=w.store))
    try:
        (room / 'taken').write_bytes(b'')
        cmd = [program, 'window', w.folder, '--on', on, '--out', room / 'taken']
        for name, value in recipe.items():
            cmd += ['--set', f'{name}={value}']
        cmd += ['--finish'] if finished else []
        cmd += ['--measured', pathlib.Path(measured).resolve()] if finished and measured else []
        cmd += ['--without', without] if without and without != 'restoration' else []
        cmd += ['--camera', camera] if camera else []
        cmd += ['--filled-by', filled_by] if filled_by else []
        try:
            _run(cmd, _environment(w.store, {}), room / 'log.txt')
        except RuntimeError as why:
            said = str(why)
            if THERE.search(said):
                return None
            found = re.search(r'^[Ee]rror: (.*)', said, re.M | re.S)
            return (found[1] if found else said).strip()
        return None
    finally:
        shutil.rmtree(room, ignore_errors=True)


def _in_words(said, known, finished=False):
    """The program's refusal, short, with the kind of the switch in front."""
    named = re.search(r'--set (\S+): a kept window cannot be folded under it', said)
    if not named:                                           # with the call's own arguments for the program's
        said = re.sub(r'(?:with )?--filled-by (\w+)', r"with filled_by='\1'", said.splitlines()[0])
        said = re.sub(r'--camera (?="?\w+"? is not)', 'camera=', re.sub(r'(?:as in )?--camera ([\w-]+:\d+)', r"as in camera='\1'", said))
        return said.replace('--measured FILE', 'measured=, a file')
    name, about = named[1], known.get(named[1])
    takes = re.findall(r'STREHL_[A-Z0-9_]+', said.partition('it takes:')[2])
    late = name in ALONE or about and _after(name, known)
    if name in FOLDS or name in FINISHES and finished:          # the source takes it, so a program that does not is another one
        return f'{name}: {"finish" if name in FINISHES else "a fold of a kept window"} takes it by this source, and this program does not: it may be older'
    if name in FINISHES:
        return f'{name} acts after the merge: add finished=True'
    if name in ALONE:
        return f"{name} acts where the restoration measures the lens: finish(w, w.recipe | {{'{name}': ...}}, alone=True) takes it, and arms does not"
    if late:
        return f'{name} acts after the merge, and no finished place of a kept window takes it: render.fold shows it on a whole stack'
    if about and about.get('stage') == 'merge':
        how = ELSEWHERE[name][1] if name in ELSEWHERE else 'So window(..., switches=...) fills a new one under it, or render.fold a whole stack'
        return f'{name} acts in the merge, and is none of the {len(FOLDS)} switches that a kept window is folded under. {how}'
    if about:
        return f'{name} acts before the merge or changes no pixel: a kept window cannot show it. window(..., switches=...) fills one under it'
    close = difflib.get_close_matches(name, {*takes, *(k for k in known if k.startswith('STREHL_'))}, 1, .75)
    return f'{name}: this program does not know it' + (f'. It knows {close[0]}' if close else '')


def _faults(w, program, recipe, on, finished, camera, filled_by, measured, without, known):
    """All that is wrong with one set, in words: each switch that the program does not take, each value, what does not go together. What the
    program refuses beyond that it is asked for once these are mended, for one fault can bring another."""
    out = [f for k, v in recipe.items() if w.recipe.get(k) != v and (f := _value(k, v, known))]
    left = dict(recipe)
    while says := _program_says(w, program, left, on, finished, camera, filled_by, measured, without):
        named = re.search(r'--set (\S+): a kept window cannot be folded under it', says)
        if not named or left.pop(named[1], None) is None:
            out += [_in_words(says, known, finished)] if not out else []
            break
        out = [f for f in out if not f.startswith(named[1] + '=')] + [_in_words(says, known, finished)]
    return out + _together(recipe, on)


def _key(w, program, recipe, planes, without, on, finished, camera, measured):
    """All that decides what an arm is. Its hash is the name that the arm is kept under."""
    own = w.folder / 'finish.json'
    numbers = pathlib.Path(measured) if measured else own if finished and own.is_file() else None
    key = {'form': FORM, 'program': program, 'window': (w.folder / 'window.sha256').read_text().strip(), 'place': [int(v) for v in w._place],
           'turn': w.turn, 'recipe': recipe, 'planes': planes, 'without': without, 'on': on, 'finished': bool(finished), 'camera': camera,
           'measured': _sha(numbers.read_bytes()) if numbers else None}
    given = pathlib.Path((recipe or {}).get('STREHL_RESTORE_FROM') or '')          # a switch that names a file: what is in it decides, not its name
    if given.is_file():
        key['restoration'] = _sha(given.read_bytes())
    return json.loads(json.dumps(key))


def _ready(folder, key):
    """An arm that was kept whole: its record; None where there is none. A changed file is refused, not used."""
    if not (folder / 'arm.json').is_file():
        return None
    told = json.loads((folder / 'arm.json').read_text('utf-8'))
    if told['key'] != key:
        raise ValueError(f'{folder} holds another arm than its name says. Look at it; nothing is written over')
    for name, sha in told['files'].items():
        if _sha((folder / name).read_bytes()) != sha:
            raise ValueError(f'{folder / name} is not as it was kept. Delete that folder, or say again=True: then the arm is made anew')
    return told


def _keep(folder, key, a, words):
    """Write an arm: beside its place first, and under its name when it is whole."""
    folder.parent.mkdir(exist_ok=True)
    part = pathlib.Path(tempfile.mkdtemp(prefix='.part-', dir=folder.parent))
    try:
        files = {}
        arrays = {'merge.npy': a.merge, 'finished.npy': a._lying} if isinstance(a, Finish) else {'merge.npy': a.light}
        for name, v in arrays.items():
            if v is not None:
                np.save(part / name, np.ascontiguousarray(v))
                files[name] = _sha((part / name).read_bytes())
        about = {k: v for k, v in a.about.items()}
        mine = ({'measured_from': a._made_from, 'marks': list(a.marks), 'colours': a._numbers_from} if isinstance(a, Finish) else
                {'how': a._how, 'filled': a._filled, 'hull': a._hull, 'twice': a._twice, 'numbers': [int(n) for n in a.numbers], 'of': a._of,
                 'same_build': a.same_build})
        (part / 'arm.json').write_text(json.dumps({'key': key, 'files': files, 'words': words, 'about': about, 'said': a.said,
                                                   'warnings': a.warnings, **mine}, indent=1), 'utf-8')
        if folder.exists():
            shutil.rmtree(folder)
        os.rename(part, folder)
    finally:
        shutil.rmtree(part, ignore_errors=True)


def _back(w, folder, told, again):
    """The merge or the finished place that lies in a folder of arms."""
    get = lambda name: np.load(folder / name)
    if 'finished.npy' in told['files']:
        a = Finish(w, told['about'], '', get('finished.npy'))
        a.said, a._made_from, a.marks, a._numbers_from = told['said'], told['measured_from'], told['marks'], told['colours']
        a.merge = get('merge.npy') if 'merge.npy' in told['files'] else None
    else:
        a = Arm()
        a.light, a.about, a.said, a.same_build = get('merge.npy'), told['about'], told['said'], told['same_build']
        a.numbers, a._of, a._how, a._filled, a._hull, a._twice = (told[k] for k in ('numbers', 'of', 'how', 'filled', 'hull', 'twice'))
        kept, of = w.planes, [w.numbers.index(n) for n in a.numbers]
        a._planes, a._numbers, a._place_of = _Lazy(len(of), lambda k: kept[of[k]], w), a.numbers, _whose(w)
        a._plain = again
    a.warnings = told['warnings']
    return a


@call
def arms(w, sets, *, finished=False, on='card', measured=None, camera=None, filled_by=None, again=False):
    """Merges an opened place under several named sets of switches, and keeps each to use again.

    When: Which switch mends it, and which of five? I want today's merge and each of the others by name, and not make one twice.
    Changes: keeps each arm in w.store, in the folder arms: 12 bytes a pixel of the place, and with finished=True as much again for
        all that the window keeps. Neither the window nor the photograph is touched. It never asks. Delete the folder, and the next
        call makes them again.
    Group: Beside the calls
    Asked as: arms, arm, several sets of switches, many folds, fold several recipes, compare recipes, compare switches, compare arms,
        variants of a merge, try many switches, a row of folds, switch by switch, keep a fold, use a fold again, cache a fold, ablation,
        which switch did it, sweep, a ladder of values, flag, does a flag change anything, does a switch change anything here
    Arguments:
        w (a window): what `window` gave.
        sets ({name: {switch: value}}): each set is laid over the recipe that the window was filled under, w.recipe. {} is that
            recipe alone, so {'today': {}, ...} is a good beginning: the others are held against the first. A value of
            None takes a switch out. Two words may stand beside the switches: 'planes', the numbers of the planes to merge, and
            'without', a part left out. Both are as in fold. With finished=True 'without': 'restoration' leaves that out.
        finished (True or False): carries each on to the finished picture, as finish does. Then a set may also hold the switches
            of the glint layer and of the restoration, and the place must lie 256 px from a cut edge.
        on ('card' or 'processor'): where it is merged.
        measured (a file): with finished=True, the whole picture's numbers for a window that has none of its own. See finish.
        camera (a name and an ISO): of a window that an older build filled, as in 'ILCE-7CR:100'.
        filled_by (a build's name): for a window that another build filled, for a look only.
        again (True or False): makes them anew, though they are kept.
    Example:
        m = made_stack()                                 # a small beetle that a program drew
        w = window(m.stack, at=m.places['mirror'], size=400, store=m.store)
        haze = {'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative-contrast'}
        k = m.sharp['mirror']
        near = {'planes': range(k - 2, k + 3)}
        a = arms(w, {'today': {}, 'the haze switch': haze, 'near planes only': near})
        print(a)
        print(drawing(w, a, cell=20))                    # how strongly each draws, by size of detail
        print(price(w, a['today'], a))                   # what else each one moved
        a['the haze switch'].light
    Gives: the arms by name: a['today'] is a merge as fold gives it, or a finished place as finish does. print(a) says of each
        what it was made under, and how much of it parts from the first, in any colour. An arm that parts nowhere is named: its switch did nothing.
        Before anything is merged every set is looked at, and one refusal names in each every switch that this program does not
        know, that acts before or after the merge or that no kept window is folded under, and every value that it does not take. For that the
        program itself is asked, without a plane being read. What else it refuses, such as two switches together, it names one at a time,
        once those are mended. python scripts/bench and the name of a switch says whether a kept window shows it: of those that act in the
        merge 19 do.
        An arm is kept under the hash of the program, the window with its place, and all that was asked. So another
        program, another place or another value makes a new one. What was kept is read again and its hash looked at.
    Costs: for each arm that is not kept a fold, or a finish. Where BENCH_LOCKS is set each takes its own turn, for 14 GB of free
        memory, or as many as BENCH_NEED_GB says. Inside `with render.held(...)` it takes no second one.
    Cannot: say which arm is better: drawing, price and sheet take them all, and judge has two read blind. Show a switch that acts
        before the merge, such as one of the placing: that needs a new window. Keep .winner, .sure and .chosen: fold has them. Fold by a
        rule of your own: that is fold(w, rule=...). See that an arm was made while an older bench stood here.
    Near: fold, finish, drawing, price, sheet, judge
    """
    if not isinstance(sets, dict) or not sets:
        raise ValueError("sets= is {name: {switch: value}}, such as {'today': {}, 'the haze switch': {...}}")
    if on not in ('card', 'processor'):
        raise ValueError(f"on= is 'card' or 'processor', not {on!r}")
    if measured and not finished:
        raise ValueError('measured= is of the finished picture: add finished=True')
    program = _program(w.program)
    sha, known = _sha(program.read_bytes()), closed._register()
    out, todo, wrong = Arms(w, sha), {}, []
    for name, asked in sets.items():
        try:
            recipe, planes, without = _set(w, name, asked, finished)
        except (ValueError, TypeError) as why:
            wrong.append((name, str(why)))
            continue
        key = _key(w, sha, recipe, planes, without, on, finished, camera, measured)
        folder = pathlib.Path(w.store) / 'arms' / _sha(json.dumps(key, sort_keys=True).encode())[:24]
        out.recipes[name], out.folders[name] = recipe, folder
        out._words[name] = (_other(w, recipe).strip(', ') or 'as the window was filled') + (
            f', planes {planes[0]} to {planes[-1]}, {len(planes)} of {len(w.numbers)}' if planes else '') + (f', without the {without}' if without else '')
        told = None if again else _ready(folder, key)
        todo[name] = recipe, planes, without, key, folder, told
        if told is not None:
            continue
        wrong += [(name, f) for f in _faults(w, program, recipe, on, finished, camera, filled_by, measured, without, known)]
    if wrong:
        said = {}
        for name, fault in wrong:
            said.setdefault(fault, []).append(name)
        raise ValueError(f'Nothing was merged. Take out or mend what is named here, and the others run. {len({n for n, _ in wrong})} of the {len(sets)} sets cannot be:' + ''.join(
            f'\n  {", ".join(map(repr, names))}: {fault}' for fault, names in said.items()))
    need = _reads.asked() or NEED
    done = {}
    for name, (recipe, planes, without, key, folder, told) in todo.items():
        if told is None and folder in done:                     # two names for one set
            told = _ready(folder, key)
        more = {'camera': camera, 'filled_by': filled_by}
        plain = None if without else lambda r=recipe, p=planes: fold(w, r, planes=p, without='clamp', on=on, **more)
        if told is None:
            with _pace.held(f'arms: {name}', need, 'BENCH_NEED_GB'):
                if finished and (planes or without not in (None, 'restoration')):
                    after = {k: v for k, v in recipe.items() if _after(k, known)}
                    a = fold(w, {k: v for k, v in recipe.items() if k not in after}, planes=planes, without=None if without == 'restoration' else without,
                             on=on, **more)
                    of = a.light
                    a = finish(w, after, light=a, on=on, measured=measured, without='restoration' if without == 'restoration' else None, **more)
                    a.merge = of                                # finish keeps none of a merge that it was handed
                elif finished:
                    a = finish(w, recipe, on=on, measured=measured, without=without, **more)
                else:
                    a = fold(w, recipe, planes=planes, without=without, on=on, **more)
            _keep(folder, key, a, out._words[name])
            out.made.append(name)
            told = _ready(folder, key)
        elif not told.get('same_build', True):
            _aloud(f'for a look only: another build filled this window, {w.build}')
        done[folder] = True
        out[name] = _back(w, folder, told, plain)
    return out


def _after(name, known):
    return name.startswith('STREHL_GLINT_LAYER') or (known.get(name) or {}).get('stage') == 'after'
