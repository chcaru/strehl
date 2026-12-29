"""Every name that one file of the bench asks of another: is it there? And what the head took away that main's new files ask."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import ast, pathlib, importlib
S = pathlib.Path('C:/strehl-scratch/impl/wt/tb-review-wholejobs4/scripts'); sys.path.insert(0, str(S)); import bench
n = bad = 0
for f in [*S.glob('*.py'), *S.glob('bench/*.py')]:
    if f.name.startswith('test-help'): pass
    try: tree = ast.parse(f.read_text('utf-8'))
    except SyntaxError: print('no parse', f.name); continue
    names = {}
    for x in ast.walk(tree):
        if isinstance(x, ast.ImportFrom) and (x.level or (x.module or '').startswith('bench')):
            base = 'bench' + ('.' + x.module if x.level and x.module else '' if x.level else (x.module or '')[5:])
            for a in x.names:
                if a.name == '*': continue
                try: m = importlib.import_module(base)
                except Exception as e: print('no import', f.name, base, e); continue
                n += 1
                if not hasattr(m, a.name):
                    try: importlib.import_module(base + '.' + a.name)
                    except ImportError: bad += 1; print('MISSING', f.name, x.lineno, base, a.name); continue
                o = sys.modules.get(base + '.' + a.name)
                if o is not None and type(getattr(m, a.name, o)).__name__ == 'module' or o is not None and not hasattr(m, a.name): names[a.asname or a.name] = o
    for x in ast.walk(tree):
        if isinstance(x, ast.Attribute) and isinstance(x.value, ast.Name) and x.value.id in names:
            n += 1
            if not hasattr(names[x.value.id], x.attr): bad += 1; print('MISSING', f.name, x.lineno, x.value.id, x.attr)
print(n, 'names asked,', bad, 'missing')
