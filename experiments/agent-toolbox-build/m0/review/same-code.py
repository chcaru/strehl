"""Claim 8: are the bench's __init__ before and after the same code, docstrings, imports and @call aside? Run: python same-code.py <worktree>"""
import ast, subprocess, sys
def strip(text):
    t = ast.parse(text)
    for n in ast.walk(t):
        if isinstance(n, (ast.FunctionDef, ast.ClassDef, ast.Module)):
            if n.body and isinstance(n.body[0], ast.Expr) and isinstance(n.body[0].value, ast.Constant): n.body = n.body[1:]
            if hasattr(n, 'decorator_list'): n.decorator_list = [d for d in n.decorator_list if getattr(d, 'id', '') != 'call']
    t.body = [b for b in t.body if not isinstance(b, ast.ImportFrom) and not (isinstance(b, ast.Assign) and b.targets[0].id == '__all__')]
    return ast.dump(t)
a, b = (subprocess.run(['git', 'show', f'{r}:scripts/bench/__init__.py'], cwd=sys.argv[1], capture_output=True, text=True, encoding='utf-8').stdout for r in ('a47aef2c0', '4a1f62ba9'))
print('same code:', strip(a) == strip(b), len(a), len(b))
