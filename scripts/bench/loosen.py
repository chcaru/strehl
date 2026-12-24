"""Cutting a tool loose from the animal that it was made on: what `put` does to a text before it goes on a shelf.

    text, needs, said = loosen(text, 'skin')

In the tool's own function typed numbers become handles with their old value, so that the next animal can move them. Places and
files of the first animal are taken out there, and asked for by name. Paths and private names in the words go too, and `said`
has a line for each thing. What else the file holds, its helpers and its own test, keeps its numbers.

Nothing here runs a tool. That the new text gives what the old one gave is for `put` to show, on made patches: where it does
not, `put` keeps the code as it was typed.
"""
import ast
import builtins
import collections
import getpass
import inspect
import io
import os
import pathlib
import re
import textwrap
import tokenize
import types

# A name that holds a place in most programs of the lanes: a whole number of 100 or more under it is a place.
PLACES = set('x y x0 y0 x1 y1 cx cy at place places row col rows cols left right top bottom seam line points outline spot'.split())
# Whole numbers in these calls give an array its form, and no picture its look.
FORM = set('reshape pad ones zeros empty full range arange mean sum max min median std repeat roll rot90 transpose swapaxes stack '
           'concatenate blur GaussianBlur dilate erode getStructuringElement resize broadcast_to'.split())
FUNCTIONS = ast.FunctionDef, ast.AsyncFunctionDef


def _path(start):
    """A path runs to the quote that closes it, or else to the end of its line: folders have blanks in their names."""
    quoted = [rf"""(?<={q}){start}[^{q}\n]*""" for q in ('"', "'", '`')]
    return 'path', '|'.join([*quoted, rf"""(?<!["'`]){start}[^\n]*"""])


PATTERNS = [
    _path(r'(?<![A-Za-z])[A-Za-z]:(?:\\\\|[\\/])'),
    _path(r'\\\\[\w.-]+\\'),
    _path(r'(?<![\w./])/(?:home|Users|mnt|media|Volumes|[a-z])/'),
    _path(r'~[\\/]'),
    ('folder', r"""[\w-]*(?:\d{4}-\d{2}-\d{2}|\d{8})[-_T ]\d{2}[-_:h]?\d{2}[\w-]*"""),
    ('shot', r"""\b_?(?:DSC|IMG)_?\d{3,}[\w.]*"""),
    ('shot', r"""[\w-]+\.(?:arw|straw|dng|nef|cr3)\b"""),
    ('address', r"""[\w.+-]+@[\w-]+\.[\w.]+"""),
]
PLACE = [r'\((?!\s*\d+\s*,\s*\d+\s*,\s*[1-4]\s*\))\s*\d{3,5}(?:\.\d+)?\s*,\s*\d{3,5}(?:\.\d+)?\s*(?:,\s*[\d.]+\s*)*\)',
         r'\bx\s*[=:]?\s*\d{3,5}\s*(?:,|and)?\s*y\s*[=:]?\s*\d{3,5}\b', r'\b(?:row|column)s?\s+\d{3,5}\b']
# What `put` leaves in, and names: any date, any number of a place's size, any words with a slash.
MONTH = '(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*'
DATE = (r'[\w-]*(?<!\d)(?:19|20)\d{2}([-_./]?)(?:0[1-9]|1[0-2])\1(?:0[1-9]|[12]\d|3[01])(?!\d)[\w-]*'
        r'|\b\d{1,2}[./-]\d{1,2}[./-](?:19|20)\d{2}\b'
        rf'|\b\d{{1,2}}\.? {MONTH}\.? (?:19|20)\d{{2}}\b|\b{MONTH}\.? \d{{1,2}},? (?:19|20)\d{{2}}\b')
SIZE = r'(?<![\w.,])(?:\d{4,5}|\d{1,2},\d{3})(?!\w|[.,]\d)'


def names():
    """Names that go out of every text: this PC's and its user's, and each line of `private.txt` on your own shelf."""
    out = {os.environ.get('USERNAME'), os.environ.get('USER'), os.environ.get('COMPUTERNAME')}
    try:
        out.add(getpass.getuser())
    except (OSError, KeyError, ImportError):
        pass
    own = pathlib.Path(os.environ.get('BENCH_SHELF') or '.') / 'private.txt'
    if os.environ.get('BENCH_SHELF') and own.is_file():
        out |= {row.strip() for row in own.read_text('utf-8').splitlines()}
    return sorted((n for n in out if n and len(n) > 2), key=len, reverse=True)


def _name(n):
    """A name as people write it into code: Aunt Mary, aunt_mary, aunt-mary."""
    return r'(?<![^\W_])' + r'[\W_]*'.join(re.escape(w) for w in re.findall(r'[^\W_]+', n) or [n]) + r'(?![^\W_])'


def private(text, places=True):
    """[(what, the words)] for every private word and every place in a text."""
    got = [(what, m.group(0)) for what, p in PATTERNS for m in re.finditer(p, text, re.I if what == 'shot' else 0)]
    got += [('name', m.group(0)) for n in names() for m in re.finditer(_name(n), text, re.I)]
    if places:
        got += [('place', m.group(0)) for p in PLACE for m in re.finditer(p, text)]
    return got


def clean(words):
    """Words with every private thing and every place taken out, and what was taken."""
    gone = private(words)
    for what, found in sorted(gone, key=lambda g: -len(g[1])):
        words = words.replace(found, f'[a {what}]' if what != 'address' else '[an address]')
    return words, gone


def _number(node):
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
        node = node.operand
    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        return node.value
    return None


def _numbers(node):
    """How often each number is typed in a piece of code."""
    return collections.Counter(repr(n.value) for n in ast.walk(node) if isinstance(n, ast.Constant) and _number(n) is not None)


def is_place(node):
    """A pair or a rectangle of pixel addresses, or a list of them."""
    if not isinstance(node, (ast.Tuple, ast.List)) or not node.elts:
        return False
    if all(isinstance(e, (ast.Tuple, ast.List)) for e in node.elts):
        return all(is_place(e) for e in node.elts)
    got = [_number(e) for e in node.elts]
    if len(got) == 3 and got[2] in (1, 2, 3, 4):                   # (400, 400, 3) is an array's form
        return False
    return len(got) in (2, 3, 4) and None not in got and got[0] >= 100 and got[1] >= 100


def _own(node):
    """The parts of a function that run in its own room: not those of a function or a class inside it."""
    for n in ast.iter_child_nodes(node):
        yield n
        if not isinstance(n, (*FUNCTIONS, ast.ClassDef, ast.Lambda)):
            yield from _own(n)


def _names(node):
    """The names that a piece of code takes from outside itself. A variable of its own called `small` is not the function."""
    loads = {n.id for n in ast.walk(node) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load)}
    if not isinstance(node, FUNCTIONS):
        return loads
    typed = {n for g in ast.walk(node) if isinstance(g, ast.Global) for n in g.names}
    given = {a.arg for a in ast.walk(node.args) if isinstance(a, ast.arg)}
    stored = {n.id for n in _own(node) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)}
    return loads - given - stored | typed


class _Loosen(ast.NodeVisitor):
    def __init__(self, text, main, known=('', ''), asks=()):
        self.lines = [row.encode('utf-8') for row in text.splitlines(keepends=True)]
        self.starts = [0]
        for row in self.lines:
            self.starts.append(self.starts[-1] + len(row))
        self.raw = b''.join(self.lines)
        self.tree = ast.parse(text)
        self.main = next(n for n in self.tree.body if isinstance(n, ast.FunctionDef) and n.name == main)
        stood = ast.parse(known[0])
        self.stood = _numbers(stood)                      # all numbers of the shelf's text, and those of its own function
        self.known = sum((_numbers(n) for n in stood.body if getattr(n, 'name', '') == known[1]), collections.Counter())
        self.used = {getattr(n, 'id', '') or getattr(n, 'arg', '') or getattr(n, 'name', '') for n in ast.walk(self.tree)
                     if isinstance(n, (ast.Name, ast.arg, *FUNCTIONS, ast.ClassDef))}
        body = [n for n in _own(self.main) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)]
        given = {a.arg for a in ast.walk(self.main.args) if isinstance(a, ast.arg)}
        once = {n.id for n in body if sum(m.id == n.id for m in body) == 1} - given
        self.whole = {id(n.value): n.targets[0].id for n in _own(self.main) if isinstance(n, ast.Assign)
                      and len(n.targets) == 1 and getattr(n.targets[0], 'id', '') in once}    # `ceiling = .8` keeps its name
        self.typed = {id(n.value) for n in ast.walk(self.main) if isinstance(n, (ast.Assign, ast.keyword))}
        self.edits, self.new, self.said, self.hint, self.asks = [], [], [], '', set(asks)
        self.needs = {}                                   # name: its first value as typed, or None: ask the old program for it

    def span(self, n):
        return (self.starts[n.lineno - 1] + n.col_offset, self.starts[n.end_lineno - 1] + n.end_col_offset)

    def free(self, name):
        name, n = re.sub(r'\W', '_', name) or 'number', 1
        got = name
        while got in self.used or got in vars(builtins):
            n += 1
            got = f'{name}_{n}'
        self.used.add(got)
        return got

    def take(self, node, what, at_door=False):
        """A place or a file: out of the function, and asked for."""
        a, b = self.span(node)
        name = self.hint
        if not at_door:
            hint = what if what == 'file' and id(node) not in self.typed else self.hint or what      # and not `load`, the call
            name = self.whole.get(id(node)) or self.free(hint + ('_here' if hint in self.used else ''))
            self.new.append((name, 'None'))
        self.edits.append((a, b, 'None' if at_door else name))
        self.needs[name] = self.raw[a:b].decode()
        self.said.append(f'taken out: a {what} of the first animal, now asked for as {name}=')

    def handle(self, node, value):
        a, b = self.span(node)
        name = self.whole.get(id(node)) or self.free((self.hint or 'number') + ('_is' if self.hint in self.used else ''))
        self.new.append((name, self.raw[a:b].decode()))
        self.edits.append((a, b, name))
        self.said.append(f'a handle now: {name}={value}')

    def visit(self, node, hint=None):
        before = self.hint
        if hint is not None:
            self.hint = hint
        super().visit(node)
        self.hint = before

    def visit_JoinedStr(self, node):
        pass

    def visit_Assign(self, node):
        names = [t.id for t in node.targets if isinstance(t, ast.Name)]
        for t in node.targets:
            if isinstance(t, ast.Subscript):
                self.visit(t)
        self.visit(node.value, names[0] if names else '')

    def visit_keyword(self, node):
        self.visit(node.value, node.arg or '')

    def visit_Call(self, node):
        name = node.func.attr if isinstance(node.func, ast.Attribute) else getattr(node.func, 'id', '')
        self.visit(node.func)
        for a in node.args:
            self.visit(a, self.hint if isinstance(a, ast.Starred) else name)
        for k in node.keywords:
            self.visit(k)

    def visit_BinOp(self, node):
        self.visit(node.left)
        self.visit(node.right, 'power' if isinstance(node.op, ast.Pow) else self.hint)

    def visit_Compare(self, node):
        self.visit(node.left)
        for c in node.comparators:
            self.visit(c, 'limit')

    def visit_Subscript(self, node):
        self.visit(node.value)
        for n in ast.walk(node.slice):                             # an axis or a channel stays; row 7400 does not
            v = n.value if isinstance(n, ast.Constant) and type(n.value) is int else 0
            if v >= 100:
                self.hint, before = 'row', self.hint
                self.take(n, 'place')
                self.hint = before

    def visit_match_case(self, node):
        """`case 4:` stays: a name in its place would fit everything."""
        for n in [node.guard, *node.body]:
            if n is not None:
                self.visit(n)

    def visit_AnnAssign(self, node):
        if node.value is not None:
            self.visit(node.value, getattr(node.target, 'id', ''))

    def visit_FunctionDef(self, node):
        if node is self.main:
            defaults = list(zip((node.args.posonlyargs + node.args.args)[::-1], node.args.defaults[::-1]))
            defaults += [(a, d) for a, d in zip(node.args.kwonlyargs, node.args.kw_defaults) if d is not None]
            for arg, value in defaults[::-1]:
                v, text = _number(value), getattr(value, 'value', None)
                place = is_place(value) or (arg.arg in PLACES and type(v) is int and abs(v) >= 100)
                if place or isinstance(text, str) and private(text, places=False):
                    self.hint = arg.arg
                    self.take(value, 'place' if place else 'file', at_door=True)
        for n in node.body[1:] if ast.get_docstring(node) else node.body:
            self.visit(n, '')

    def visit_Tuple(self, node):
        had = _numbers(node)
        if is_place(node) and self.hint in FORM:                   # (256, 256) handed to a resize
            return
        if is_place(node) and not had - self.known:
            self.known -= had
        elif is_place(node):
            self.take(node, 'place')
        else:
            self.generic_visit(node)

    visit_List = visit_Tuple

    def visit_Constant(self, node):
        v = node.value
        if type(v) in (int, float) and self.known[repr(v)] > 0:       # it stood in the shelf's own text already
            self.known[repr(v)] -= 1
        elif isinstance(v, str):
            if private(v, places=False):
                self.take(node, 'file')
        elif type(v) in (int, float):
            if type(v) is int and self.hint in PLACES and abs(v) >= 100 and id(node) in self.typed:
                self.take(node, 'place')                           # typed bare: `y = 6575`, and not 903.3 in a sum
            elif type(v) is int and self.hint in FORM:
                pass
            elif v not in (0, 1, 2):
                self.handle(node, v)

    def beside(self):
        """The constants beside the function that it alone uses, and that nothing changes after they were typed."""
        inside = {n for g in ast.walk(self.tree) if isinstance(g, ast.Global) for n in g.names}
        used = _names(self.main)
        others = [_names(n) for n in self.tree.body if n is not self.main and not isinstance(n, (ast.Import, ast.ImportFrom))]
        stored = collections.Counter(n.id for n in _own(self.tree) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store))
        for n in self.tree.body:
            name = getattr(n.targets[0], 'id', '') if isinstance(n, ast.Assign) and len(n.targets) == 1 else ''
            if name in used - inside and stored[name] == 1 and not any(name in o for o in others):
                yield name, n.value

    def _holds(self, node):
        """Does a constant hold a place or a file anywhere in it?"""
        for n in ast.walk(node):
            if is_place(n) or isinstance(n, ast.Constant) and isinstance(n.value, str) and private(n.value, places=False):
                return True
            if isinstance(n, ast.Subscript) and any(type(getattr(m, 'value', None)) is int and m.value >= 100
                                                    for m in ast.walk(n.slice)):
                return True
        return False

    def go(self):
        self.visit(self.main, '')
        for name, value in self.beside():
            v, (a, b) = _number(value), self.span(value)
            new = not self.stood or _numbers(value) - self.stood
            if name in self.asks or self._holds(value) and new or name in PLACES and type(v) is int and abs(v) >= 100:
                self.new.append((name, 'None'))
                self.needs[name] = None
                self.edits.append((a, b, 'None'))
                self.said.append(f'taken out: something of the first animal, now asked for as {name}=')
            elif v is not None:
                self.new.append((name, self.raw[a:b].decode()))
                self.said.append(f'a handle now: {name}={v}')
        if self.new:
            self.edits.append(self._door())
        out = self.raw
        for a, b, words in sorted(self.edits, key=lambda e: e[:2], reverse=True):
            out = out[:a] + words.encode('utf-8') + out[b:]
        return out.decode('utf-8')

    def _door(self):
        """Where the new handles go into the function's own brackets."""
        args = self.main.args
        words = ', '.join(f'{n}={v}' for n, v in self.new)
        if args.kwarg:
            at = self.raw.rindex(b'**', 0, self.span(args.kwarg)[0])
            return at, at, words + ', '
        first = self.starts[self.main.lineno - 1]
        depth, last = 0, None
        rows = io.BytesIO(self.raw[first:]).readline
        for t in tokenize.tokenize(rows):
            if t.type == tokenize.OP and t.string in '([{':
                depth += 1
            elif t.type == tokenize.OP and t.string in ')]}':
                depth -= 1
                if not depth:
                    row = self.main.lineno - 2 + t.start[0]
                    at = self.starts[row] + len(self.lines[row].decode()[:t.start[1]].encode())
                    lead = '' if last in ('(', ',') else ', '
                    return at, at, lead + words
            if t.type not in (tokenize.NL, tokenize.COMMENT, tokenize.ENCODING):
                last = t.string
        raise ValueError('a function without brackets')


def loosen(text, main, known=('', ''), asks=()):
    """A program's text cut loose: (the text, {what it asks for: how that was typed}, what was done). `known`: the shelf's text
    that this one was changed from, and its function. `asks`: names beside the function whose worth no text can hold."""
    work = _Loosen(text, main, known, asks)
    text, said = words(work.go())
    return text, work.needs, work.said + said


def words(text):
    """A program with its comments and docstrings cleaned, and not a sign of its code changed: (the text, what was done)."""
    rows, said, cuts = text.splitlines(keepends=True), [], []
    if '__doc__' in text:                                          # it reads its own words, so they are code
        return text, said
    said_first = [n.body[0].value for n in ast.walk(ast.parse(text))
                  if isinstance(n, (ast.Module, *FUNCTIONS, ast.ClassDef)) and ast.get_docstring(n, clean=False)]
    spoken = {(v.lineno, v.col_offset) for v in said_first}
    for t in tokenize.generate_tokens(io.StringIO(text).readline):
        if t.type == tokenize.COMMENT or t.type == tokenize.STRING and t.start in spoken:
            mark = re.match(r'[A-Za-z]*("""|\'\'\'|"|\')', t.string) if t.type == tokenize.STRING else None
            first, last = (mark.end(), len(t.string) - len(mark[1])) if mark else (0, len(t.string))
            new, gone = clean(t.string[first:last])
            if gone:
                cuts.append((t.start, t.end, t.string[:first] + new + t.string[last:]))
                said += [f'taken out of the words: a {what}' for what, _ in gone]
    for (r0, c0), (r1, c1), new in reversed(cuts):
        rows[r0 - 1:r1] = [rows[r0 - 1][:c0] + new + rows[r1 - 1][c1:]]
    return ''.join(rows), said


def left(text, python=False):
    """What stays in a text and may be of the first animal or of its person: a line for each kind."""
    some, spoken = [], [text]
    if python:
        some = [n.value for n in ast.walk(ast.parse(text)) if isinstance(n, ast.Constant) and isinstance(n.value, str)]
        spoken = [t.string for t in tokenize.generate_tokens(io.StringIO(text).readline) if t.type == tokenize.COMMENT]
        spoken += [v for v in some if '\n' in v]
    slashed = [' '.join(v.split()) for v in some if re.search(r'[\\/]', v) and '\n' not in v]
    slashed += [m.group(0).strip('.,;:()') for v in spoken for m in
                re.finditer(r'\S*[^\W_][\w.-]*[\\/][\w.-]*[^\W_]\S*', v)]
    dates = [m.group(0) for m in re.finditer(DATE, text)]
    numbers = [m.group(0) for m in re.finditer(SIZE, text)]
    hold = private(text)
    out = []
    if numbers:
        out.append(f"left in, and it looks like a place: {', '.join(sorted(set(numbers)))}. Is it this animal's?")
    out += [f'left in, and it looks private: a {what}, {w!r}' for what, w in dict.fromkeys(hold)]
    rest = [w for w in dict.fromkeys(slashed + dates) if not any(w in h for _, h in hold)]
    if rest:
        out.append(f"left in, with a slash or a date: {', '.join(map(repr, rest))}. Is one of them private?")
    return out


def text_of(f):
    """A function as a program of its own: its text, the imports it uses, and the helpers and numbers that stand beside it."""
    if f.__closure__ or f.__name__ == '<lambda>':
        raise ValueError('a lambda, or a function that borrows names from the function round it, cannot be put. '
                         'Write it at the left edge of a file')
    try:
        inspect.getsource(f)
    except (OSError, TypeError):
        raise ValueError(f'the text of {f.__name__} is not on disk. Write it into a file, and put the file') from None
    imports, before, done, asks = [], [], set(), []

    def add(g):
        text = textwrap.dedent(inspect.getsource(g))
        for name in sorted(_names(ast.parse(text).body[0])):
            if name in done or name == g.__name__ or name not in g.__globals__:
                continue
            done.add(name)
            v = g.__globals__[name]
            if isinstance(v, types.ModuleType):
                imports.append(f'import {v.__name__}' + (f' as {name}' if name != v.__name__ else ''))
            elif hasattr(v, 'form') and hasattr(v, 'handles'):
                imports.append('from bench.shelf import use')
                before.append(f'{name} = use({v.name!r}, quiet=True)\n')
            elif isinstance(v, (types.FunctionType, type)) and v.__module__ == g.__module__:
                before.append(add(v) if isinstance(v, types.FunctionType) else textwrap.dedent(inspect.getsource(v)))
            elif isinstance(v, (int, float, str, bool, tuple, list, dict, type(None))) and _literal(v):
                before.append(f'{name} = {v!r}\n')
            elif hasattr(v, '__module__') and hasattr(v, '__name__'):
                imports.append(f'from {v.__module__} import {v.__name__}'
                               + (f' as {name}' if name != v.__name__ else ''))
            else:
                before.append(f'{name} = None\n')
                asks.append(name)
        return text
    main = add(f)
    parts = ['\n'.join(sorted(set(imports), key=lambda i: ('bench' in i, i)))] if imports else []
    parts += [p.rstrip('\n') for p in before] + [main.rstrip('\n')]
    return '\n\n'.join(parts) + '\n', asks


def _literal(v):
    """Can its text stand for it?"""
    try:
        return len(repr(v)) < 2000 and ast.literal_eval(repr(v)) == v
    except (ValueError, SyntaxError):
        return False
