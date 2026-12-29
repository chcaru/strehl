"""Which functions of the two finishes are word for word a function of the file that a card names? Reads text only."""
import os, sys; sys.path.insert(0, os.environ['MEMGUARD']); import memguard; memguard.limit(1)
import ast, pathlib, subprocess, tomllib
def far(f):
    p = pathlib.Path(f)
    if p.is_file(): return p.read_text('utf-8')
    g = subprocess.run(['git', 'show', 'HEAD:./' + f], capture_output=True); return g.stdout.decode('utf-8') if not g.returncode else ''
def fs(t):
    try: return {ast.dump(ast.Module(n.body, [])): n.name for n in ast.walk(ast.parse(t)) if isinstance(n, ast.FunctionDef) and n.end_lineno - n.lineno > 2}
    except SyntaxError: return {}
cards = {}
for c in pathlib.Path('shelf').glob('*/card.toml'):
    f = tomllib.loads(c.read_text('utf-8')).get('from', {}).get('file', '')
    t = far(f) if f.endswith('.py') else ''
    if not f.endswith('.py'): print('no Python file named:', c.parent.name, f)
    elif not t: print('not found:', c.parent.name, f)
    cards[c.parent.name] = fs(t)
for p in sorted(pathlib.Path('finishes').glob('*/*.py')):
    own = fs(p.read_text('utf-8'))
    hit = {n: [own[k] for k in own.keys() & d.keys()] for n, d in cards.items()}
    hit = {n: v for n, v in hit.items() if v}
    print(p.parent.name, p.name, len(own), hit)
