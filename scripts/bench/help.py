"""help: every call on one screen, a page for each, a search in your own words. Made from the code.

How a call carries its help, for whoever builds the next one:

 1. Write `@call` over `def`, and put the name into `__all__` of `__init__.py`. That is all the wiring.
 2. Its page is its docstring, and nothing else is written anywhere. First one sentence, what it does; it
    stands on the one screen too. Then parts, each at the margin: `When:` (the complaint that sends a
    photographer to it, in his words), `Changes:` (nothing, a file or a step; how that is taken back;
    whether it may ask), `Group:` (one of GROUPS), `Asked as:` (what people type who do not know the call,
    with commas), `Arguments:`, `Example:`, `Gives:`, `Costs:`, `Cannot:`, `Near:`.
 3. A call that does two things has two lines under `Changes:` and `Costs:`, each beginning with `- `.
 4. An argument is a line `name (what it is, with its unit): sentence`. The default is read from the code.
 5. The example starts from `made_stack()` and ends with one expression: the thing it made. If that is a
    picture it is drawn, and the page gives its path. It must run as it stands, in seconds.
 6. `Costs:` says what is spent (a render, disk, the card), never a time: the runs on this PC add it.
 7. `Cannot:` ends with what can. `Not yet:` (may be left out) lists arguments of the design that you did
    not build, `name: what to do until then`. A refused call prints that line. Name no call that is not built.
 8. Write a docstring on every class that you hand out, with its attributes, and on its properties:
    `help(thing)` reads them. Take your line out of `planned.py`.
 9. Run `python scripts/test-help.py`, with BENCH_PROGRAM naming a built strehl.
"""
import ast
import builtins
import contextlib
import difflib
import functools
import hashlib
import importlib
import inspect
import io
import json
import os
import pathlib
import pydoc
import re
import struct
import sys
import textwrap
import time
import zlib

import numpy as np

GROUPS = ('Open a photograph', 'See', 'Take and give', 'Change the merge', 'Change the picture',
          'The stage', 'Keep', 'Share', 'Beside the calls')
PARTS = ('When', 'Changes', 'Group', 'Asked as', 'Arguments', 'Example', 'Gives', 'Costs', 'Cannot',
         'Not yet', 'Near')
CALLS = {}                                      # name: the call, in the order they were built
ROOT = pathlib.Path(__file__).resolve().parents[2]
SHELL = 'python scripts/bench'                  # typed in the repository's folder
GUARDS = (                                      # section 11 of the design; a test holds the names together
    ('The shots', 'Deleting or compacting a capture. Ask, with the list. Shots are read, never written.'),
    ('The house', 'Publishing, sending to anybody but your person, showing to an online model. Ask, with the '
                  'exact pixels and words.'),
    ('The rig', 'Shutter wear, a lamp or a plug, a moved animal. Ask, unless a limit was set beforehand.'),
    ("Everybody's Strehl", "A default or a control. It takes the project's checks, then a person's yes."),
    ("A stranger's code", 'What it could do to this PC. Ask once for each author.'),
    ('What a person made', 'A version, saved settings, a finished file, the installed program. Never write over '
                           'it: new work gets a new name.'),
    ('The PC', 'A full disk, a frozen graphics card, a program pushed out of memory. Look at what is free first, '
               'and follow the rules of this PC for sharing its card.'))


def call(f):
    """Make `f` one of the calls: it has a page, and says what it takes when it is refused."""
    @functools.wraps(f)
    def checked(*given, **named):
        try:
            inspect.signature(f).bind(*given, **named)
        except TypeError as why:
            raise TypeError(_refusal(f, named, why)) from None
        return f(*given, **named)
    CALLS[f.__name__] = checked
    return checked


@call
def help(what=None, *, run=False):
    """Shows every call on one screen, the page of one, or the nearest to what you want.

    When: I do not know what there is, or what it is called.
    Changes: nothing. A search that finds nothing is written down on this PC, for whoever mends the help.
    Group: Beside the calls
    Asked as: manual, man, documentation, instructions, how do I, list of calls, commands, what can I do
    Arguments:
        what (a call, its name, a sentence, 'tour', 'guards', or a thing in your hand): nothing gives the one
            screen; a sentence is a search; 'tour' runs every call on the made beetle; 'guards' says what cannot
            be taken back; a window or a merge says what it holds.
        run (True or False): with a call, runs its example here and now.
    Example:
        help('this pit looks painted')
    Gives: text on the screen. For what is not of the bench, Python's own help answers.
    Costs: nothing; with run=True, or for the tour, what the example costs.
    Cannot: open a photograph's own history. The words of the design stand in
        docs/proposals/agent-toolbox-4/words.md.
    Near: made_stack
    """
    name = what if isinstance(what, str) else getattr(what, '__name__', '')
    if what is None:
        text = screen()
    elif isinstance(what, str) and what == 'tour':
        return _tour()
    elif isinstance(what, str) and what == 'guards':
        text = guards()
    elif name in CALLS and (isinstance(what, str) or what is CALLS[name]):
        if run:
            _show(name, run_example(name))
            return
        text = page(name)
    elif isinstance(what, str):
        text = _planned_page(what) if what in _planned() else search(what)
    elif (what if isinstance(what, type) else type(what)).__module__.split('.')[0] == __package__:
        text = thing(what)
    else:
        return pydoc.help(what)
    _say(text)


# ---- the one screen ----------------------------------------------------------------------------

def screen():
    """Every call that runs, by group; under them the names of what does not run yet."""
    out = ['THE BENCH: open a stack of focus planes, see why a place looks as it does, merge it again.', '',
           f'  {SHELL} fold                      the page of one call',
           f'  {SHELL} "a film over dark legs"   what to reach for, in your own words',
           f'  {SHELL} tour                      every call in turn, on a small made beetle',
           "  In a script: import sys; sys.path.insert(0, 'scripts'); from bench import *",
           '  Then help(fold) is the same page, and help(w) says what the thing in your hand holds.']
    for group in GROUPS[:-1]:
        out += ['', group] if any(parts(n)['Group'] == group for n in CALLS) else []
        out += [f'  {n:<11} {parts(n)["For"]}' for n in CALLS if parts(n)['Group'] == group]
    out.append('')
    if _planned():
        out += _wrap(f'Not built yet: {", ".join(_planned())}. The page of each says how it goes by hand, '
                     f'{SHELL} {next(iter(_planned()))}; all of them: {TONIGHT}', 98)
    out += _wrap(f'Other words, each with a page: {", ".join(n for n in CALLS if parts(n)["Group"] == GROUPS[-1])}.', 98)
    if 'stack' in CALLS:
        out.append("Sign every stack: stack(name, author='...'). Without it undo does not know you tomorrow.")
    out += ['What you do to a photograph can be taken back. What cannot: ' + f'{SHELL} guards',
            f'The program that merges: {_program_line()}']
    return '\n'.join(out)


def guards():
    return '\n'.join(['Change what you like in a photograph, and do not ask first. Seven things cannot be undone:', '',
                      *(line for k, (name, text) in enumerate(GUARDS, 1)
                        for line in _wrap(f'{name}. {text}', 98, f'  {k}. ', '     ')),
                      '', f'Why, and what is marked: {DESIGN}, section 11.'])


def _program_line():
    p = os.environ.get('BENCH_PROGRAM')
    return p if p else 'none named. Set BENCH_PROGRAM to a strehl that was built from this source.'


# ---- the page of a call ------------------------------------------------------------------------

def parts(name):
    """The parts of a call's docstring, `For` being its first sentence."""
    text = inspect.cleandoc(CALLS[name].__doc__ or '')
    cut = re.split(rf'^({"|".join(PARTS)}):[ \t]*', text, flags=re.M)
    out = {'For': ' '.join(cut[0].split())}
    for part, body in zip(cut[1::2], cut[2::2]):
        out[part] = (textwrap.dedent(body).strip('\n') if part == 'Example' else inspect.cleandoc(body)).strip()
    return out


def listed(text):
    """`name (what): sentence` lines, going on over more deeply set lines: {name: (what, sentence)}."""
    out, last = {}, None
    for line in textwrap.dedent('\n' + text).strip('\n').splitlines():
        new = re.match(r'([\w, ]+?)(?: \((.*?)\))?: (.*)', line)
        if new and not line.startswith(' '):
            for last in new[1].split(', '):
                out[last] = [new[2] or '', new[3]]
        elif last:
            out[last][1] += ' ' + line.strip()
    return {k: tuple(v) for k, v in out.items()}


def page(name):
    """A call's page of eight lines: when to reach for it, what it changes, what it takes, an example, what
    it gives, what it costs, what it cannot do, and what is near."""
    p, out = parts(name), [f'{name}{inspect.signature(CALLS[name])}', '']

    def row(head, body):
        for k, one in enumerate(re.split(r'(?:^|\n)- ', body.strip()) if body.strip().startswith('- ') else [body]):
            if one.strip() or not body.strip():
                out.extend(_wrap(one, 98, f'  {head:<9}', ' ' * 11))
                head = ''

    def takes(arg, body):
        out.extend(_wrap(body, 98, f'    {arg:<14} ', ' ' * 19) if len(arg) < 15 else
                   [f'    {arg}', *_wrap(body, 98, ' ' * 19, ' ' * 19)])

    row('When', f'"{p.get("When", "")}" {p.get("For", "")}')
    row('Changes', p.get('Changes', ''))
    row('Takes', '')
    named = inspect.signature(CALLS[name]).parameters
    for arg, (what, sentence) in listed(p.get('Arguments', '')).items():
        default = named[arg].default if arg in named else None
        stands = '' if default in (None, inspect.Parameter.empty) else f' {default!r} if you say nothing.'
        takes(arg, f'{what}: {sentence}{stands}')
    row('Example', f'it runs as it stands: {SHELL} run {name}')
    out.extend('    ' + line for line in p.get('Example', '').splitlines())
    made = _ran(name)
    if made and made.get('picture'):
        out.append(f'    # its picture: {made["picture"]}')
    row('Gives', p.get('Gives', ''))
    row('Costs', p.get('Costs', ''))
    out += _wrap(_seconds(made), 98, ' ' * 11, ' ' * 11)
    row('Cannot', p.get('Cannot', ''))
    until = {}
    for arg, (_, sentence) in listed(p.get('Not yet', '')).items():
        until.setdefault(sentence, []).append(arg + '=')
    if until:
        out.append(' ' * 11 + 'Arguments of the design that are not built, and what to do until then:')
    for sentence, args in until.items():
        takes(', '.join(args), sentence)
    row('Near', ', '.join(n for n in re.findall(r'\w+', p.get('Near', '')) if n in CALLS))
    return '\n'.join(out)


def _wrap(text, wide, first='', rest=''):
    """One paragraph as lines, no word cut."""
    return textwrap.wrap(' '.join(text.split()), wide, initial_indent=first, subsequent_indent=rest,
                         break_on_hyphens=False, break_long_words=False) or [first.rstrip()]


def _refusal(f, named, why):
    """What a call says when it cannot take what it was given."""
    name, takes = f.__name__, inspect.signature(f).parameters
    p = parts(name) if name in CALLS else {}
    not_yet, said = listed(p.get('Not yet', '')), []
    for word in (w for w in named if w not in takes):
        if word in not_yet:
            said.append(f'{name} has no {word}= yet. Until it has: {not_yet[word][1]}')
            continue
        close = difflib.get_close_matches(word, takes, 1) or [
            a for a, (what, line) in listed(p.get('Arguments', '')).items()
            if re.search(rf'\b{re.escape(word)}\b', f'{what} {line}')][:1]
        said.append(f'{name} has no {word}=.' + (f' It has {close[0]}=.' if close else
                                                 f' It takes {", ".join(takes)}.'))
    return ' '.join(said or [f'{name}: {why}.']) + f' Its page: help({name}), or {SHELL} {name}'


# ---- what is not built -------------------------------------------------------------------------

def _planned():
    from .planned import PLANNED
    return {p.name: p for p in PLANNED if p.name not in CALLS}


def _planned_page(name):
    p = _planned()[name]
    return '\n'.join([f'{name}: NOT BUILT. Step {p.step} of the design builds it.', *_wrap(p.sentence, 98), '',
                      *_by_hand(name), '',
                      f'What it will take: {DESIGN}, section 4; agent-toolbox-4/words.md beside it.'])


def _by_hand(name):
    """How a call that is not built goes by hand."""
    p, out = _planned()[name], [f'{name} is not built, and by hand it goes so:']
    rows = _tonight(p.tonight)
    for row in (*p.hand, *rows) or ['nobody has written that down yet.']:
        out += _wrap(row, 98, '  - ', '    ')
    if re.search(r'\b[DK]/', ' '.join(rows)):
        out += _wrap(_shorts(), 98, '  ', '  ')
    return out + (_wrap(f'From {TONIGHT}. Read its four traps first.', 98, '  ') if rows else [])


DESIGN = 'docs/proposals/2026-12-agent-toolbox-4.md'
TONIGHT = 'docs/proposals/agent-toolbox-4/tonight.md'


def _text(file):
    try:
        return (ROOT / 'docs/proposals/agent-toolbox-4' / file).read_text(encoding='utf-8')
    except OSError:
        return ''


def _shorts():
    """What the letters D and K stand for in those rows, in the page's own words."""
    return ' '.join(re.findall(r'`[DK]`\s+is\s+`.*?`', _text('tonight.md'), re.S))


def _table(file, heading):
    """The rows of the first table under a heading of a page of the design; none without the page."""
    body = _text(file).partition(f'\n## {heading}\n')[2].partition('\n## ')[0]
    plain = lambda cell: re.sub(r'\[(.*?)\]\(.*?\)', r'\1', cell).replace('*', '').strip()
    rows = [[plain(c) for c in line.strip('|').split(' | ')] for line in body.splitlines()
            if line.startswith('|') and not line.startswith('| ---')]
    return rows[1:]


def _tonight(keys):
    """What to type until a call is built: the rows of the design's own page for that."""
    return [f'{row[0]}: {row[1]}' for key in keys for row in _table('tonight.md', 'The calls')
            if row[0].startswith(key)]


# ---- the search --------------------------------------------------------------------------------

IDLE = set('a an and any are as at be been but by can could did do does ever for from get had has have he her '
           'here him his how i in into is it its just know like make me my need of off on one only or other our '
           'please she should so some something that the their them then there these they thing this to too up '
           'us want was way we were what when where which who why will with would you your before after'.split())


def _stems(text):
    """The words of a sentence without their endings."""
    out = []
    for word in re.findall(r"[a-z0-9]+", text.lower().replace("'s", '')):
        if word in IDLE or len(word) < 2:
            continue
        for end in ('ings', 'ing', 'edly', 'ed', 'ies', 'es', 's', 'ly', 'e', 'y'):
            if word.endswith(end) and len(word) - len(end) >= 3:
                word = word[:-len(end)]
                break
        out.append(word[:-1] if len(word) > 3 and word[-1] == word[-2] else word)
    return out


def _cards():
    """Everything that can be found: (kind, name, sentence, the words that count much, those that
    count little)."""
    for name in CALLS:
        p = parts(name)
        yield ('a call', name, p['For'], ' '.join(p.get(k, '') for k in ('When', 'Asked as', 'For')),
               ' '.join(p.get(k, '') for k in ('Changes', 'Arguments', 'Gives', 'Cannot', 'Not yet')))
    yield ('what cannot be taken back', 'guards', 'Seven things that you ask for first, or never do.',
           'delete old shots clear out throw away free disk space compact publish post upload send mail online lamp '
           'plug camera default install overwrite', ' '.join(t for _, t in GUARDS))
    for p in _planned().values():
        yield 'not built yet', p.name, p.sentence, f'{p.asked} {p.sentence}', ''
    for row in _table('words.md', 'Words with one meaning'):
        yield 'word', row[0], row[1], '', ''


def _shelf(words):
    """What the shelf's own search says to these words, line by line; nothing where this copy has no shelf."""
    if not (ROOT / 'shelf/index.txt').is_file():
        return []
    try:
        shelf = importlib.import_module(f'{__package__}.shelf').shelf
    except ImportError:
        return []
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        got = shelf(words)
    return out.getvalue().splitlines() if got else []


def search(words):
    """The nearest calls, tools and words of the bench. An empty answer is written down."""
    asked, cards = dict.fromkeys(_stems(words)), []
    for kind, name, sentence, much, little in _cards():
        much, little = set(_stems(f'{name} {much}')), set(_stems(little))
        cards.append([kind, name, sentence, much, little])
    many = lambda s: sum(s in c[3] or s in c[4] for c in cards)
    worth = {s: 1 / (1 + many(s)) ** 0.5 for s in asked if many(s)}
    found = []
    for kind, name, sentence, much, little in cards:
        score = sum(w * (1 if s in much else 0.25 if s in little else 0) for s, w in worth.items())
        if score > 0:
            found.append((-score, kind, name, sentence))
    found.sort(key=lambda f: f[0])
    calls = [f for f in found if f[1] != 'word']
    best = [f for f in calls if f[0] <= calls[0][0] * 0.5][:5] if calls else []
    tools = _shelf(words)
    if not best and not tools:
        note = _home() / 'help-found-nothing.txt'
        with open(note, 'a', encoding='utf-8') as f:
            f.write(words.replace('\n', ' ') + '\n')
        return (f'Nothing here answers "{words}". It is written down in {note}, for whoever mends the help.\n'
                f'{SHELL} shows every call on one screen.')
    out = [f'Nearest to "{words}":', '']
    for _, kind, name, sentence in best:
        out += _wrap(f'{name} ({kind}): {sentence}', 98, '  ', '      ')
    words = [f for f in found if f[1] == 'word']
    if words:
        out += ['', 'Words:']
        for _, _, name, sentence in words:
            out += _wrap(f'{name}: {sentence}', 98, '  ', '      ')
    if tools:
        out += ['', 'On the shelf of shared tools:']
        for line in tools:
            out += _wrap(line, 98, '  ', '      ')
    if best:
        first = best[0][2]
        out += ['', *(_by_hand(first) if first in _planned() else []), f'The whole page of {first}: {SHELL} {first}']
    return '\n'.join(out)


# ---- a thing in the hand -----------------------------------------------------------------------

def thing(it):
    """What a window, a merge or the made stack holds, and which calls take it."""
    kind = it if isinstance(it, type) else type(it)
    out = [f'A {kind.__name__.lower().strip("_")}.',
           *_wrap(kind.__doc__ or 'It has no page.', 98)]
    for name, member in inspect.getmembers(kind):
        if name[0] != '_' and member.__doc__ and (isinstance(member, property) or inspect.isfunction(member)):
            call_ = '' if isinstance(member, property) else str(inspect.signature(member)).replace('self, ', '')
            out += _wrap(member.__doc__, 98, f'  .{name}{call_}  ', '      ')
    named = kind.__name__.lower()
    takes = [n for n in CALLS if any(named in what.lower().split() for what, _ in listed(parts(n)['Arguments']).values())]
    return '\n'.join(out + ['', 'Calls that take it: ' + (', '.join(takes) or 'none that is built') + '.'])


# ---- examples that run -------------------------------------------------------------------------

def run_example(name):
    """Run a call's example as it stands and hand back what its last line gave."""
    import bench
    tree = ast.parse(parts(name)['Example'])
    *body, last = tree.body
    if not isinstance(last, ast.Expr):
        raise ValueError(f'the example of {name} must end with one expression: the thing it made')
    names = {n: getattr(bench, n) for n in bench.__all__}
    started = time.perf_counter()
    exec(compile(ast.Module(body, []), f'<example of {name}>', 'exec'), names)
    gave = eval(compile(ast.Expression(last.value), f'<example of {name}>', 'eval'), names)
    spent = time.perf_counter() - started
    runs = _runs()
    before = _ran(name) or {}
    runs[name] = {'key': _key(name), 'first': before.get('first', round(spent, 1)), 'last': round(spent, 1),
                  'picture': _draw(gave, name)}
    (_home() / 'help-runs.json').write_text(json.dumps(runs, indent=1), encoding='utf-8')
    return gave


def _home():
    from .made import home
    return home()


def _runs():
    try:
        return json.loads((_home() / 'help-runs.json').read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {}


def _key(name):
    """A run counts for this example, this source and this program only."""
    p = pathlib.Path(os.environ.get('BENCH_PROGRAM') or 'none')
    stamp = f'{p} {p.stat().st_size} {p.stat().st_mtime_ns}' if p.is_file() else 'none'
    text = parts(name)['Example'] + inspect.getsource(sys.modules[CALLS[name].__module__]) + stamp
    return hashlib.sha256(text.encode()).hexdigest()[:16]


def _ran(name):
    run = _runs().get(name)
    return run if run and run['key'] == _key(name) else None


def _seconds(run):
    if not run:
        return 'Not timed: its example has not run on this PC.'
    return (f'Time: on the made stack here, {run["first"]:g} s at first and {run["last"]:g} s the last time, '
            'beside whatever else ran. A real stack of four shots a plane has some 400 times the pixels.')


def _draw(it, name):
    """An array [i, j, 3] as a PNG on disk: square root of the light, the brightest hundredth burnt."""
    it = getattr(it, 'light', it)
    if not (isinstance(it, np.ndarray) and it.ndim == 3 and it.shape[2] == 3):
        return None
    a = np.nan_to_num(it.astype(float))
    if a.dtype.kind == 'f':
        a = np.sqrt(np.clip(a / max(float(np.percentile(a, 99)), 1e-9), 0, 1)) * 255
    a = a.astype(np.uint8)
    chunk = lambda kind, data: (struct.pack('>I', len(data)) + kind + data
                                + struct.pack('>I', zlib.crc32(kind + data)))
    rows = b''.join(b'\0' + row.tobytes() for row in a)
    out = _home() / 'pictures' / f'{name}.png'
    out.parent.mkdir(exist_ok=True)
    out.write_bytes(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', a.shape[1], a.shape[0], 8, 2, 0, 0, 0))
                    + chunk(b'IDAT', zlib.compress(rows)) + chunk(b'IEND', b''))
    return str(out)


def _show(name, gave):
    shape = f', {" x ".join(map(str, gave.shape))}' if isinstance(gave, np.ndarray) else ''
    _say(f'{name} ran. ' + ('' if gave is None else f'Its example gave a {type(gave).__name__}{shape}. ')
         + (f'Its picture: {_ran(name)["picture"]}' if _ran(name)['picture'] else ''))


def _tour():
    """Every call that runs, in the order of a day's work, on the made stack."""
    _say('THE TOUR: each stop is one call, on a small beetle that a program drew.\n'
         f'The program that merges: {_program_line()}')
    order = ('made_stack', 'stack', 'renders', 'look', 'lost', 'window', 'fold', 'develop', 'layer', 'retouch',
             'compose', 'undo', 'keep', 'offer', 'ask', 'shelf', 'use', 'put')
    stops = [n for n in order if n in CALLS] + [n for n in CALLS if n not in (*order, 'help')]
    for k, name in enumerate(stops, 1):
        _say(f'\n{k}. {name}. {parts(name)["For"]}\n' + textwrap.indent(parts(name)['Example'], '    '))
        try:
            _show(name, run_example(name))
        except FileNotFoundError as why:
            _say(f'It did not run: {why}')
    _say(f'\nGo on from any stop: {SHELL} {stops[-1]} is a page.')


# ---- is a page whole? --------------------------------------------------------------------------

def faults(name):
    """What is wrong with a call's page, without running anything: a list of sentences."""
    p, takes = parts(name), inspect.signature(CALLS[name]).parameters
    out = [f'{name}: no {part}' for part in ('For', *PARTS) if part != 'Not yet' and not p.get(part)]
    if p.get('Group') and p['Group'] not in GROUPS:
        out.append(f'{name}: no group is called {p["Group"]}')
    if p.get('Changes', '').startswith('- ') != p.get('Costs', '').startswith('- '):
        out.append(f'{name}: Changes and Costs do not both say two things')
    out += [f'{name}: Not yet sends to {n}, which is not built' for n in _planned()
            if re.search(rf'\b{n}\(', p.get('Not yet', ''))]
    if len(p['For']) > 90:
        out.append(f'{name}: its sentence has {len(p["For"])} characters and does not fit the screen')
    told = listed(p.get('Arguments', ''))
    out += [f'{name}: argument {a} is not on its page' for a in takes if a not in told]
    out += [f'{name}: its page has an argument {a} that the code lacks' for a in told if a not in takes]
    out += [f'{name}: {a} stands under Not yet and is built' for a in listed(p.get('Not yet', '')) if a in takes]
    out += [f'{name}: Near names {n}, which is no call' for n in re.findall(r'\w+', p.get('Near', ''))
            if n not in CALLS and n not in _planned() and not hasattr(sys.modules[__package__], n)]
    try:
        tree = ast.parse(p.get('Example', ''))
    except SyntaxError as why:
        return out + [f'{name}: its example does not read: {why}']
    used = [n for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in CALLS]
    if name not in [n.func.id for n in used]:
        out.append(f'{name}: its example does not call it')
    for n in used:
        given = [None] * len(n.args), {k.arg: None for k in n.keywords if k.arg}
        try:
            inspect.signature(CALLS[n.func.id]).bind(*given[0], **given[1])
        except TypeError as why:
            out.append(f'{name}: its example calls {n.func.id} wrongly: {why}')
    return out


def _say(text):
    """Print, whatever letters the window can show."""
    code = getattr(sys.stdout, 'encoding', None) or 'utf-8'
    builtins.print(text.encode(code, 'replace').decode(code), flush=True)
