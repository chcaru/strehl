"""Rows of the shelf that write themselves: what a kept recipe did, read out of the recipe and typed by nobody. `put(recipe)` comes here.

A step belongs to a card when one of three things is true, and only then does the card get a row:
  a  it loaded that tool: the line of the history holds the tool's name and the fingerprint of its text
  b  the function that the step calls is the card's own, word for word, with all that this one leans on
  c  the merge was made with every line of a card that is a recipe line, and not only with what the engine does by default
What is only like a card, by its words, is printed and gives no row.

A row holds closed words alone: the kind of subject, a mark, how it ended, whether a person chose it, and fingerprints. Nothing that somebody
wrote into a recipe reaches a row or the screen: no name of a step that is not made of the shelf's own words, no sentence, no path.
"""
import ast
import hashlib
import importlib
import json
import pathlib
import re
import secrets
import tomllib

from . import closed, loosen, photograph as ph

remake = importlib.import_module('.remake', __package__)             # the module: `bench.remake` is the call of that name

WORD = r'[A-Za-z]+(?:[ -][A-Za-z]+){0,3}'                    # a kind of subject: a few plain words
GONE = 'a later keep of the same photograph does without it'


class Read:
    """A recipe as it was read. `kind`, what it is, in our words; `who`, a code for the photograph; `mark`, the fingerprint of this very keep;
    `subject`, a kind of animal or ''; `chosen`, whether it holds its person's word; `loaded`, {tool: fingerprint}; `merges`, a dict of
    switches each; `programs`, {file: text}; `steps`, [(name, words, program)]."""

    def __init__(self, kind, who, mark, steps, merges=(), programs=None, subject='', chosen=False, loaded=None):
        self.kind, self.who, self.mark, self.steps, self.merges = kind, ph.digest(who), ph.digest(mark)[:16], steps, list(merges)
        self.programs, self.subject, self.chosen, self.loaded = programs or {}, subject, chosen, loaded or {}


def is_one(what):
    """Is it something that `put` reads rows from: a finish by its name or folder, the folder of a kept recipe, or a photograph?"""
    if isinstance(what, ph.Stack):
        return True
    if not isinstance(what, (str, pathlib.Path)) or not str(what):
        return False
    try:
        return str(what) in remake.names() or (pathlib.Path(what) / 'recipe.toml').is_file() or (pathlib.Path(what) / remake.CARD).is_file()
    except (OSError, ValueError):
        return False


def read(what):
    from .shelf import Refused
    if isinstance(what, ph.Stack):
        return _photograph(what)
    if str(what) in remake.names():
        return _finish(remake.Finish(what))
    folder = pathlib.Path(what)
    if (folder / remake.CARD).is_file():
        if folder.resolve().parent != remake._root().resolve():
            raise Refused('a finish is read from finishes/ of this repository. Name it by its name')
        return _finish(remake.Finish(folder.name))
    try:
        r = tomllib.loads((folder / 'recipe.toml').read_text('utf-8'))
        shots = (folder / 'shots.json').read_bytes()
        programs = {f.name: f.read_text('utf-8') for f in sorted(folder.glob('*.py')) if f.name != 'make.py'}
        steps = [(str(q.get('name', '')), f"{q.get('why', '')} {q.get('mark', '')}", str(q.get('program', ''))) for q in r.get('row', [])]
        merges = [{k: str(v) for k, v in m.get('switches', {}).items()} for m in r.get('merge', [])]
        return Read('a kept recipe', hashlib.sha256(shots).hexdigest(), [json.dumps(r, sort_keys=True, default=str), programs], steps, merges, programs)
    except (OSError, ValueError, AttributeError, TypeError) as why:
        raise Refused(f'that folder is no whole kept recipe ({type(why).__name__}): recipe.toml, shots.json and its programs lie in it') from None


def _finish(f):
    sha = f.kept.get('master_sha256')
    merges = [{k: str(v) for k, v in m.get('switches', {}).items()} for m in f.card.get('merge', []) if sha and m.get('sha256') == sha]
    steps = [(str(r['name']), str(r['what']), str(r.get('program', ''))) for r in f.rows]
    return Read('a finish', f'finish {f.name}', [f.text, sha], steps, merges, {p.name: p.read_text('utf-8') for p in sorted(f.folder.glob('*.py'))},
                str(f.card.get('from', {}).get('first', '')), 'as its person chose it' in str(f.card.get('answers', '')))


def _photograph(S):
    """Its history: the steps that are on. One that was undone, waits or was refused gives nothing."""
    from .history import Kept
    from .shelf import Refused
    try:
        lines = Kept.history(S, True)
    except Exception as why:                                # noqa: BLE001 - what the history says may hold a path
        raise Refused(f'the history of this photograph cannot be read ({type(why).__name__}): S.history() says more') from None
    on = [r for r in lines if r.act == 'step' and r.state == 'on']
    held = {n for r in lines if r.act == 'keep' and r.all.get('by', {}).get('kind') == 'person' for n in r.all.get('holds') or []}
    loaded, chosen = {}, set()
    for r in on:
        what = r.all.get('what')
        got = re.fullmatch(r'([a-z0-9][a-z0-9-]*) from the shelf, ([0-9a-f]{16})', str(what.get('made_by', ''))) if isinstance(what, dict) else None
        if got:
            loaded[got[1]] = got[2]
            chosen |= {got[1]} if r.n in held else set()
    return Read('a photograph', f'photograph {S.name}', [(r.n, str(r.all.get('what'))) for r in on], [(r.name, r.says, '') for r in on],
                chosen=chosen, loaded=loaded)


# --- whose step it is -------------------------------------------------------------------------------------------------

def _tops(text):
    """({name: its function}, {name: the dump of its value}, [all the rest that runs], {name here: (file or None, name there)}) of one program."""
    defs, values, rest, brought = {}, {}, [], {}
    for n in ast.parse(text).body:
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            defs[n.name] = n
        elif isinstance(n, ast.ImportFrom) and n.module and not n.level:
            brought |= {a.asname or a.name: (n.module, a.name) for a in n.names}
        elif isinstance(n, ast.Import):
            brought |= {a.asname or a.name: (a.name, None) for a in n.names}
        else:
            rest.append(n)
            if isinstance(n, ast.Assign):
                values |= {t.id: ast.dump(n.value) for t in n.targets if isinstance(t, ast.Name)}
    return defs, values, rest, brought


def _calls(node):
    """What a piece of code names: a name, or (module, name) where it takes one out of a module."""
    out = set()
    for n in ast.walk(node):
        if isinstance(n, ast.Name):
            out.add(n.id)
        elif isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name):
            out.add((n.value.id, n.attr))
    return out


def _reached(first, files):
    """{(file, function)} that the program `first` can come to, through the other programs of the recipe too."""
    seen, left = set(), [(first, c) for n in files[first][2] for c in _calls(n)]
    while left:
        file, c = left.pop()
        defs, _, _, brought = files[file]
        if isinstance(c, tuple):
            there, name = brought.get(c[0], ('', ''))
            file, name = (f'{there}.py', c[1]) if name is None else ('', '')
        elif c in defs:
            name = c
        else:
            there, name = brought.get(c, ('', ''))
            file = f'{there}.py'
        if name and file in files and name in files[file][0] and (file, name) not in seen:
            seen.add((file, name))
            left += [(file, c) for c in _calls(files[file][0][name])]
    return seen


def _leans(main, defs, values):
    """The other functions and the values that a function comes to in its own file."""
    seen, left = set(), [main]
    while left:
        for c in _calls(defs[left.pop()]):
            if isinstance(c, str) and c not in seen and c != main and (c in defs or c in values):
                seen.add(c)
                left += [c] if c in defs else []
    return seen


def _word_for_word(tool, main, files, reached):
    """Does a step come to this tool's own function, and does all that it leans on stand there as in the tool?"""
    defs, values, _, _ = _tops(tool)
    if main not in defs:
        return False
    needs = _leans(main, defs, values)
    for file, name in reached:
        theirs, held = files[file][0], files[file][1]
        if name == main and ast.dump(theirs[name]) == ast.dump(defs[main]) and all(
                ast.dump(theirs[n]) == ast.dump(defs[n]) if n in defs and n in theirs else n in values and held.get(n) == values[n] for n in needs):
            return True
    return False


def _whose(r, everything):
    """{tool: why}, for every tool that this recipe used."""
    from .shelf import _print_of, _text, switches
    out, files = {}, {}
    usual = {s.name: str(s.about.get('default', '')) for s in switches()}
    for name, text in r.programs.items():
        try:
            files[name] = _tops(text)
        except (SyntaxError, ValueError):
            continue                                        # a program that no Python reads calls nothing
    reached = {p: _reached(p, files) for p in {program for _, _, program in r.steps} if p in files}
    for e in everything.values():
        if e.kind != 'tool' or not e.loose:
            continue
        text = _text(e.file)
        if r.loaded.get(e.name) == _print_of(text):
            out[e.name] = 'a step loaded it, and this very text'
        elif e.form == 'recipe line':
            lines = {k: str(v) for k, v in tomllib.loads(text).items()}
            if any(all(m.get(k) == v for k, v in lines.items()) for m in r.merges) and any(usual.get(k) != v for k, v in lines.items()):
                out[e.name] = 'the merge holds every line of it'
        elif e.form == 'python':
            try:
                if any(_word_for_word(text, e.main(text), files, some) for some in reached.values()):
                    out[e.name] = 'a step calls its function, word for word'
            except (SyntaxError, ValueError):
                continue
    return out


# --- the subject, and its mark ----------------------------------------------------------------------------------------

def _rows_of(everything, root):
    """Every row that is known: on the cards, and in the uses of this shelf."""
    from .shelf import read_card
    yield from (row for e in everything.values() for row in e.card.get('ran', []))
    for f in sorted((root / 'uses').glob('*/*.toml')):
        yield from read_card(f).get('ran', [])


def _subject(r, given, everything):
    from .shelf import Refused, short
    known = {str(s).casefold(): str(s) for e in everything.values() if not e.own
             for s in [e.card.get('from', {}).get('first', ''), *(row.get('subject', '') for row in e.card.get('ran', []))] if s}
    if given is None:
        if r.subject.casefold() in known:
            return known[r.subject.casefold()]
        raise Refused(f"{r.kind} does not say what kind of subject it shows, or says it in a word that no card has. Name the kind, and no name of "
                      f"yours: subject='...', as {', '.join(sorted(known.values())[:6])}")
    given = ' '.join(str(given).split())
    if given.casefold() in known:
        return known[given.casefold()]
    if not re.fullmatch(WORD, given) or loosen.private(given) or short(given):
        raise Refused("subject= is a kind of animal or thing in one to four plain words, as 'green scarab'. It is no name, no path and no date")
    return given


def _mark(r, subject, given, everything, root):
    """(The random number of this animal, a line to print, the number of this photograph.) An animal that a card has keeps its number."""
    from .shelf import Refused, _save, card_text, read_card
    marks = sorted({str(row['mark']) for row in _rows_of(everything, root) if row.get('subject') == subject and re.fullmatch('[0-9a-f]{4}', str(row.get('mark', '')))})
    file = closed.folder(root / 'uses') / 'subjects.toml'
    file.parent.mkdir(exist_ok=True)
    of, keep = f"{re.sub(r'[^a-z]+', '-', subject.casefold())}-of-{r.who}", f'recipes-of-{r.who}'
    with closed.alone(file):
        known, said = read_card(file) if file.is_file() else {}, ''
        if given is not None and given != 'new' and given not in marks:
            raise Refused(f"mark= is one that a {subject} has on the shelf, {', '.join(marks) or 'and there is none'}, or 'new' for another animal")
        if given == 'new':                                  # said twice, it is the same new animal
            others = {row.get('mark') for e in everything.values() for row in e.card.get('ran', [])}
            mark = known[of] if of in known and known[of] not in others else secrets.token_hex(2)
        elif given:
            mark = given
        elif of in known:
            mark = known[of]
        elif len(marks) > 1:
            raise Refused(f"the shelf has more than one {subject}: {', '.join(marks)}. Which is this one? mark='{marks[0]}', or mark='new' for another")
        else:
            mark = marks[0] if marks else secrets.token_hex(2)
            said = f"counted as the {subject} {mark} that the shelf has. Is it another animal? mark='new'" if marks else ''
        new = known | {of: mark, keep: known.get(keep) or secrets.token_hex(4)}
        if new != known:
            _save(file, card_text(new))
    return mark, said, new[keep]


# --- the rows ---------------------------------------------------------------------------------------------------------

def _written(root, tool, text, row, photograph):
    """One row of a photograph for a tool: a later keep takes the place of an earlier one, and the same keep writes nothing."""
    from .shelf import _save, card_text, read_card
    folder = closed.folder(root / 'uses' / tool)
    folder.mkdir(parents=True, exist_ok=True)
    for file in sorted({folder / f'{text}.toml', *folder.glob('*.toml')}):
        with closed.alone(file):
            had = read_card(file) if file.is_file() else {}
            rows = had.get('ran', [])
            mine = [q for q in rows if q.get('photograph') == photograph]
            now = [q for q in rows if q not in mine] + ([row] if file.stem == text else [])
            if now != rows and not (file.stem == text and mine == [row]):
                _save(file, card_text(had | {'ran': now}))


def _taken_out(root, kept, recipe, photograph):
    """The tools that an earlier keep of this photograph had and this one has not: their last word is 'taken out'."""
    from .shelf import _save, card_text, read_card
    out = []
    for file in sorted((root / 'uses').glob('*/*.toml')):
        if file.parent.name in kept:
            continue
        with closed.alone(file):
            had = read_card(file)
            rows = [{k: v for k, v in q.items() if k != 'chosen'} | {'result': 'taken out', 'why': GONE, 'recipe': recipe}
                    if q.get('photograph') == photograph and q.get('result') == 'carried' else q for q in had.get('ran', [])]
            if rows != had.get('ran', []):
                _save(file, card_text(had | {'ran': rows}))
                out.append(file.parent.name)
    return out


def put(what, subject=None, mark=None):
    """Reads a recipe and writes the rows that it gives on your own shelf. Gives them, each with the tool's name."""
    from .shelf import HOUSE, _author, _mine, _own, _print_of, _text, cards, faults, rank
    root = _own(must=True)
    everything = _mine() | cards()                        # a changed copy of a tool gives that one no row
    r = read(what)
    subject = _subject(r, subject, everything)
    used = _whose(r, everything)
    mark, said, photograph = _mark(r, subject, mark, everything, root)
    out = []
    for tool, why in sorted(used.items()):
        chosen = tool in r.chosen if isinstance(r.chosen, set) else r.chosen
        row = {'subject': subject, 'mark': mark, 'result': 'carried', **({'chosen': True} if chosen else {}), 'text': _print_of(_text(everything[tool].file)),
               'by': _author() if _author() in HOUSE else HOUSE[1], 'recipe': r.mark, 'photograph': photograph}
        if wrong := faults({'answers': 'a use', 'ran': [row]}):
            raise AssertionError(wrong)                     # closed words cannot be wrong: this would be a fault here
        _written(root, tool, row['text'], row, photograph)
        out.append({'tool': tool} | row)
    gone = _taken_out(root, used, r.mark, photograph)

    print(f"{r.kind} of a {subject} {mark}: {len(out)} row{'s' * (len(out) != 1)} on your own shelf")
    for q in out:
        print(f"    {q['tool']}: {q['result']}{', chosen by its person' if q.get('chosen') else ''}, for {used[q['tool']]}")
    for tool in gone:
        print(f'    {tool}: taken out, for {GONE}')
    if said:
        print(f'    {said}')
    words = {w for e in everything.values() if not e.own for w in re.findall('[a-z]+', f"{e.name} {e.card.get('answers', '')} {' '.join(e.card.get('also', []))}".casefold())}
    for n, (name, about, _) in enumerate(r.steps, 1):
        its = re.findall('[a-z]+', name.casefold())
        called = f' ({name})' if re.fullmatch('[a-z]+(?:[- ][a-z]+)*', name) and {*its} <= words and not loosen.private(name) else ''
        near = next((e.name for e in rank(' '.join(re.findall('[A-Za-z]{3,}', f'{name} {about}'))[:300]) if e.kind == 'tool' and not e.own and e.name not in used), None)
        if near:
            print(f'    step {n}{called}: like {near}, by its words alone, so no row')
    print("A row that writes itself never knows a harm. What it spoiled, a person says: use(name).used(subject, 'carried', harmed='...')")
    return out
