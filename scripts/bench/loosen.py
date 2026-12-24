"""Cutting a tool loose from the animal that it was made on: what `put` does to a text before it goes on a shelf.

    text, handles, needs, said = loosen(text, 'skin')

Typed numbers become handles with their old value, so the picture stays the same and the next animal can move them. Places
and files of the first animal are taken out, and asked for. Paths and private names in the words go too. Nothing is taken
in silence: `said` has a line for each thing.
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
           'concatenate blur GaussianBlur dilate erode getStructuringElement'.split())
PATTERNS = [
    ('path', r'''(?<![A-Za-z])[A-Za-z]:(?:\\\\|[\\/])[^\s'"`,;)]*'''),
    ('path', r'''\\\\[\w.-]+\\[^\s'"`,;)]*'''),
    ('path', r'''(?<![\w./])/(?:home|Users|mnt|media|Volumes|[a-z])/[^\s'"`,;)]+'''),
    ('path', r'''~[\\/][^\s'"`,;)]+'''),
    ('folder', r'''[\w-]*(?:\d{4}-\d{2}-\d{2}|\d{8})[-_T ]\d{2}[-_:h]?\d{2}[\w-]*'''),
    ('shot', r'''\b_?(?:DSC|IMG)_?\d{3,}[\w.]*'''),
    ('shot', r'''[\w-]+\.(?:arw|straw|dng|nef|cr3)\b'''),
    ('address', r'''[\w.+-]+@[\w-]+\.[\w.]+'''),
]
PLACE = [r'\(\s*\d{3,5}(?:\.\d+)?\s*,\s*\d{3,5}(?:\.\d+)?\s*(?:,\s*[\d.]+\s*)*\)',
         r'\bx\s*[=:]?\s*\d{3,5}\s*(?:,|and)?\s*y\s*[=:]?\s*\d{3,5}\b', r'\b(?:row|column)s?\s+\d{3,5}\b']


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


def private(text, places=True):
    """[(what, the words)] for every private word and every place in a text."""
    got = [(what, m.group(0)) for what, p in PATTERNS for m in re.finditer(p, text, re.I if what == 'shot' else 0)]
    got += [('name', m.group(0)) for n in names() for m in re.finditer(rf'\b{re.escape(n)}\b', text, re.I)]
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


def is_place(node):
    """A pair or a rectangle of pixel addresses, or a list of them."""
    if not isinstance(node, (ast.Tuple, ast.List)) or not node.elts:
        return False
    if all(isinstance(e, (ast.Tuple, ast.List)) for e in node.elts):
        return all(is_place(e) for e in node.elts)
    got = [_number(e) for e in node.elts]
    return len(got) in (2, 3, 4) and None not in got and got[0] >= 100 and got[1] >= 100


class _Loosen(ast.NodeVisitor):
    def __init__(self, text, main, known=''):
        self.lines = [row.encode('utf-8') for row in text.splitlines(keepends=True)]
        self.starts = [0]
        for row in self.lines:
            self.starts.append(self.starts[-1] + len(row))
        self.raw = b''.join(self.lines)
        self.tree = ast.parse(text)
        self.main = next(n for n in self.tree.body if isinstance(n, ast.FunctionDef) and n.name == main)
        self.known = collections.Counter(repr(n.value) for n in ast.walk(ast.parse(known))
                                         if isinstance(n, ast.Constant) and _number(n) is not None)
        self.made = self._reach('small', 'harm') - self._reach(main)
        self.used = {n.id for n in ast.walk(self.tree) if isinstance(n, ast.Name)} | {
            a.arg for n in ast.walk(self.tree) if isinstance(n, ast.arguments)
            for a in n.posonlyargs + n.args + n.kwonlyargs}
        body = [n for n in ast.walk(self.main) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)]
        given = {a.arg for a in ast.walk(self.main.args) if isinstance(a, ast.arg)}
        once = {n.id for n in body if sum(m.id == n.id for m in body) == 1} - given
        self.whole = {id(n.value): n.targets[0].id for n in ast.walk(self.main) if isinstance(n, ast.Assign)
                      and len(n.targets) == 1 and getattr(n.targets[0], 'id', '') in once}    # `ceiling = .8` keeps its name
        self.edits, self.new, self.needs, self.said, self.hint, self.inside = [], [], [], [], '', False

    def _reach(self, *names):
        """These functions and all that stands in the file for them. `small` and `harm` run on made pictures: no animal's."""
        there = {(n.name if isinstance(n, ast.FunctionDef | ast.ClassDef) else getattr(n.targets[0], 'id', '')): n for n in self.tree.body
                 if isinstance(n, ast.FunctionDef | ast.ClassDef | ast.Assign)}
        got, more = set(), [n for n in names if n in there]
        while more:
            name = more.pop()
            got.add(name)
            more += [n.id for n in ast.walk(there[name]) if isinstance(n, ast.Name) and n.id in there and n.id not in got]
        return got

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

    def take(self, node, what):
        """A place or a file: out of the text, and asked for."""
        a, b = self.span(node)
        if self.inside:
            name = self.whole.get(id(node)) or self.free((self.hint or what) + ('_here' if self.hint in self.used else ''))
            self.new.append((name, 'None'))
            self.edits.append((a, b, name))
            self.needs.append(name)
        else:
            name = self.hint or what
            self.edits.append((a, b, 'None'))
            if name not in self.needs:
                self.needs.append(name)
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

    def visit_FunctionDef(self, node):
        defaults = list(zip((node.args.posonlyargs + node.args.args)[::-1], node.args.defaults[::-1]))
        defaults += [(a, d) for a, d in zip(node.args.kwonlyargs, node.args.kw_defaults) if d is not None]
        for arg, value in defaults[::-1]:
            v = _number(value)
            if is_place(value) or (arg.arg in PLACES and v is not None and abs(v) >= 100):
                self.hint, before, inside, self.inside = arg.arg, self.hint, self.inside, False
                self.take(value, 'place')
                self.hint, self.inside = before, inside
        body = node.body[1:] if ast.get_docstring(node) else node.body
        for n in body:
            self.visit(n, '')

    def visit_Tuple(self, node):
        had = collections.Counter(repr(n.value) for n in ast.walk(node) if _number(n) is not None and isinstance(n, ast.Constant))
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
            if any(what != 'place' for what, _ in private(v, places=False)):
                self.take(node, 'file')
        elif type(v) in (int, float):
            if self.hint in PLACES and abs(v) >= 100:
                self.take(node, 'place')
            elif type(v) is int and self.hint in FORM:
                pass
            elif self.inside and (v not in (0, 1, 2) if type(v) is int else v not in (0., 1., 2.)):
                self.handle(node, v)

    def go(self):
        for n in self.tree.body:
            if isinstance(n, (ast.Import, ast.ImportFrom)):
                continue
            if (getattr(n, 'name', '') or getattr(getattr(n, 'targets', [None])[0], 'id', '')) in self.made:
                continue
            self.inside = n is self.main
            self.visit(n, '')
        # A constant beside the function that it uses becomes a handle of the function too.
        uses = {n.id for n in ast.walk(self.main) if isinstance(n, ast.Name)}
        for n in self.tree.body:
            if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name) and n.targets[0].id in uses:
                name, v = n.targets[0].id, _number(n.value)
                if name in self.needs:
                    self.new.append((name, 'None'))
                elif v is not None:
                    a, b = self.span(n.value)
                    self.new.append((name, self.raw[a:b].decode()))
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


def loosen(text, main, known=''):
    """A program's text cut loose: (the text, what it asks for, what was done). The function `main` keeps its picture as
    long as nothing had to be taken out. `known`: the shelf's text that this one was changed from."""
    work = _Loosen(text, main, known)
    text = work.go()
    rows, said, cuts = text.splitlines(keepends=True), work.said, []
    spoken = {n.body[0].value.lineno: n.body[0].value for n in ast.walk(ast.parse(text))
              if isinstance(n, (ast.Module, ast.FunctionDef, ast.ClassDef)) and ast.get_docstring(n, clean=False)}
    for t in tokenize.generate_tokens(io.StringIO(text).readline):
        if t.type == tokenize.COMMENT or (t.type == tokenize.STRING and t.start[0] in spoken):
            new, gone = clean(t.string)
            if gone:
                cuts.append((t.start, t.end, new))
                said += [f'taken out of the words: a {what}' for what, _ in gone]
    for (r0, c0), (r1, c1), new in reversed(cuts):
        rows[r0 - 1:r1] = [rows[r0 - 1][:c0] + new + rows[r1 - 1][c1:]]
    return ''.join(rows), work.needs, said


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
        for name in sorted(_names(text)):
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
            elif isinstance(v, (int, float, str, bool, tuple, list, dict, type(None))) and len(repr(v)) < 2000:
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


def _names(text):
    return {n.id for n in ast.walk(ast.parse(text)) if isinstance(n, ast.Name)}
