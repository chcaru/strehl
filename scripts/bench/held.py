"""The questions that the test sets ask the help: the list of them, whether an answer holds what it must, and those that stand on no list.
For `python scripts/asked.py taken`: a lane that takes a question which only another set holds must hear of it before that set fails."""
import ast
import re

LIST = 'scripts/held-questions.txt'


def rows(folder, who=None):
    """[(question, the names that its answer must hold, the test set)] of a tree; none where it has no list."""
    file = folder / LIST
    if not file.is_file():
        return []
    some = [line.split(' | ') for line in file.read_text(encoding='utf-8').splitlines() if line and line[0] != '#']
    return [(q, names.split(), by) for q, names, by in some if who in (None, by)]


def named(text):
    """The calls and pages that an answer names, the first of them first."""
    return re.findall(r'(?m)^  (\w+) \(', text)


def missing(names, text):
    """What an answer should hold and does not."""
    have, page = named(text), text.startswith('WHAT TO INSTALL')
    def holds(name):
        kind, _, rest = name.rpartition(':')
        if kind == 'shelf':
            return bool(re.search(rf'(?<![\w-]){re.escape(rest)}(?![\w-])', text))
        if name == 'none':
            return text.startswith(('Nothing here fits', 'No call fits'))
        return rest in have[:1 if kind == 'first' else None] or name == 'python' and page or name.startswith('STREHL_') and name in text
    return [name for name in names if not holds(name)]


def asked_by_tests(file):
    """[(line, question)]: what a test set asks the help, read from its text and not run. It follows a loop to the texts that it goes through,
    and a function of the file that hands its words on to the help. It cannot see a question that is put together or read from elsewhere."""
    tree = ast.parse(file.read_text(encoding='utf-8'))
    lists = {n.targets[0].id: n.value for n in tree.body if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)}
    functions = [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)]
    hands_on, out = set(), []

    def asks(call):
        f = call.func
        return (isinstance(f, ast.Attribute) and f.attr in ('help', 'search') and isinstance(f.value, ast.Name) and f.value.id in ('bench', 'H')
                or (f.attr if isinstance(f, ast.Attribute) else getattr(f, 'id', '')) in hands_on)
    for _ in range(3):                                      # one may hand on to another
        for f in functions:
            takes = {a.arg for a in (*f.args.args, *([f.args.vararg] if f.args.vararg else []))} - {'self'}
            if f.name.startswith('test') or not takes:
                continue
            on = any(isinstance(c, ast.Call) and asks(c) and any(isinstance(a, ast.Name) and a.id in takes for a in c.args) for c in ast.walk(f))
            text = ast.unparse(f)
            if on or 'subprocess' in text and re.search(r"/ 'bench'|'scripts/bench'", text):
                hands_on.add(f.name)

    def keep(node):
        out.extend((x.lineno, x.value) for x in ast.walk(node) if isinstance(x, ast.Constant) and isinstance(x.value, str) and len(x.value.split()) > 1)

    def follow(name, loops, seen):
        for target, through in loops:
            if id(through) in seen or name not in {e.id for e in ast.walk(target) if isinstance(e, ast.Name)}:
                continue
            if isinstance(through, ast.Call) and isinstance(through.func, ast.Attribute) and through.func.attr in ('items', 'values'):
                through = through.func.value
            if isinstance(through, ast.Name) and through.id not in lists:
                follow(through.id, loops, {*seen, id(through)})
                continue
            through = lists[through.id] if isinstance(through, ast.Name) else through
            parts = getattr(through, 'elts', ())
            if isinstance(target, ast.Tuple) and parts and all(isinstance(e, (ast.Tuple, ast.List)) and len(e.elts) == len(target.elts) for e in parts):
                at = next(k for k, e in enumerate(target.elts) if name in {x.id for x in ast.walk(e) if isinstance(x, ast.Name)})
                parts = [e.elts[at] for e in parts]
            for e in parts or [through]:
                keep(e)
    for f in functions:
        loops = [(n.target, n.iter) for n in ast.walk(f) if isinstance(n, (ast.For, ast.comprehension))]
        for c in ast.walk(f):
            if isinstance(c, ast.Call) and asks(c):
                for a in c.args:
                    keep(a) if isinstance(a, ast.Constant) else follow(a.id, loops, set()) if isinstance(a, ast.Name) else None
    return sorted(set(out))


def strays(folder, known, calls):
    """[(test set, line, question)]: what the test sets of a tree ask and nobody listed. `calls`: names; a text of names alone is no question."""
    plain = {' '.join(q.split()) for q in known}
    return [(file.name, line, q) for file in sorted((folder / 'scripts').glob('test-*.py')) for line, q in asked_by_tests(file)
            if ' '.join(q.split()) not in plain and not set(q.split()) <= set(calls)]
