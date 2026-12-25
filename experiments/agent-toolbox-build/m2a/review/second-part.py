"""The root's (b) and (c): is a copy offered, does a copied text name its source, and what does a card without a tool answer?

    BENCH_SHELF=an empty scratch folder  python -B second-part.py FRESH_SHELF        (FRESH_SHELF: the fresh agent's, read only)
"""
import ast
import contextlib
import importlib
import io
import os
import pathlib
import re
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / 'scripts'))
sys.dont_write_bytecode = True
S = importlib.import_module('bench.shelf')


def said(f, *a, **k):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        got = f(*a, **k)
    return got, out.getvalue()


print('(b) does the answer of use name the copy?', 'mine=True' in said(S.use, 'soft-floor')[1],
      '| do cards?', any('mine=True' in e.line for e in S.cards().values()),
      '| a search?', 'mine=True' in said(S.shelf, 'the background is dark grey')[1])
own = pathlib.Path(os.environ['BENCH_SHELF'])
f = own / 'my-floor.py'
f.write_text(S._text(S.ROOT / 'shelf/soft-floor/soft-floor.py').replace('(3 - 2 * t)', '(3 - 2 * t) ** .8').replace('soft_floor', 'my_floor'), 'utf-8')
t, out = said(S.put, f, 'A grey ground beside clear cells, softer.')
print("    soft-floor's own text with one power changed, put as a file: from.tool is", repr(t.card['from'].get('tool', '')),
      '| what put asks:', [r for r in out.splitlines() if 'is yours' in r])


def functions(text):
    return {re.sub(r'\s+', ' ', ast.unparse(ast.Module(n.body, []))): n.name for n in ast.parse(text).body if isinstance(n, ast.FunctionDef)}


for new in sorted(pathlib.Path(sys.argv[1]).glob('*/*.py')):
    a = functions(S._text(new))
    for e in S.cards().values():
        if e.loose and e.form == 'python':
            both = {k for k in a.keys() & functions(S._text(e.file)).keys()}
            doc = [r.strip() for r in S._text(new).splitlines() if len(r.strip()) > 45 and r.strip() in S._text(e.file)]
            print(f'    {new.stem} and {e.name}: the same functions {[a[k] for k in both]}, the same long lines {len(doc)} {doc[:2]}')

print('(c) cards without a tool')
bare = [e for e in S.cards().values() if not e.loose]
empty = [e.name for e in bare if not said(S.use, e.name)[0].text]
print(f'    {len(bare)} of {len(S.cards())}; .text is empty here, without a word, for {len(empty)}')
t, out = said(S.use, 'mend')
print('    use(mend) prints:\n      ' + '\n      '.join(out.splitlines()))
print('    its text:', repr(t.text[:60]))
for what in (lambda: t(np.ones((8, 8, 3), np.float32)), lambda: S.use('mend', mine=True)):
    try:
        what()
    except S.Refused as why:
        print('    refused:', why)
asked = re.findall(r'(?m)^\d+\. (.+)$', (HERE / 'complaints.md').read_text('utf-8'))[:10]
got = [[e for e in S.shelf_search(w, kind='tool')] for w in asked]
print('    my ten complaints: first line cannot run', sum(not g[0].loose for g in got if g), '| lines that cannot run',
      sum(not e.loose for g in got for e in g), 'of', sum(map(len, got)), '| no line that runs', sum(not any(e.loose for e in g) for g in got))
