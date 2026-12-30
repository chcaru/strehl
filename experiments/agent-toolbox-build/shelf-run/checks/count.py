"""How often the shelf answers "CANNOT RUN HERE", over every kept way of asking in asked.txt.

    python count.py TREE [--signed] [--out FILE.json]

TREE is a checkout, or an unpacked one. The questions are always this checkout's own at 2e07d6ec9, so that both trees are asked
the same. --signed: every program of a copy is signed first, which shows what the reader's signatures would open. Nothing is written into TREE.
"""
import collections, contextlib, importlib, io, json, os, pathlib, re, shutil, subprocess, sys, tempfile
if os.environ.get('MEMGUARD'):
    sys.path.insert(0, os.environ['MEMGUARD']); import memguard; memguard.limit(2.5)
sys.dont_write_bytecode = True
HERE = pathlib.Path(__file__).resolve().parents[4]
tree, signed = pathlib.Path(sys.argv[1]).resolve(), '--signed' in sys.argv
said = subprocess.run(['git', '-C', str(HERE), 'show', '2e07d6ec9:./scripts/bench/asked.txt'], capture_output=True, check=True).stdout.decode('utf-8')
asked = [r.strip() for r in said.splitlines() if r.strip() and r.strip()[0] not in '#[']
sys.path.insert(0, str(tree / 'scripts')); importlib.import_module('bench'); S = sys.modules['bench.shelf']
os.environ.pop('BENCH_SHELF', None)
with tempfile.TemporaryDirectory() as room:
    if signed:
        for d in ('shelf', 'studies', 'finishes'):
            shutil.copytree(tree / d, pathlib.Path(room) / d, ignore=shutil.ignore_patterns('__pycache__', '*.jpg', 'chosen'))
        S.ROOT = pathlib.Path(room)
        for e in S.cards().values():
            if e.kind == 'tool' and e.loose and not e.ours: S.sign(e.name, 'a count')
    n, first, offers = collections.Counter(), {}, {}
    runs = lambda e: e.ours and e.form != 'advice' and not getattr(e, 'why_not', e.state in ('refused for everybody', 'gone up'))
    for q in asked:
        with contextlib.redirect_stdout(io.StringIO()) as out: got = S.shelf(q)
        tools = [e for e in got if e.kind == 'tool']
        text = out.getvalue()
        n['questions'] += 1
        n['the answer says CANNOT RUN HERE'] += 'CANNOT RUN HERE' in text
        n['it says so of the first tool'] += bool(tools) and not tools[0].loose
        n['a tool is named'] += bool(tools)
        n['the first tool named can run'] += bool(tools) and bool(runs(tools[0]))
        n['one of the first three can run'] += any(map(runs, tools[:3]))
        n['a tool is offered: use(...) loads it'] += ') loads it' in text
        offers[q] = (re.findall(r"use\('([a-z0-9-]+)'\) loads it", text) or [''])[0]
        first[q] = tools[0].name if tools else ''
    cards = [e for e in S.cards().values() if e.kind == 'tool']
    print(json.dumps(dict(n), indent=1))
    print(len(cards), 'tool cards;', sum(e.loose for e in cards), 'with a program or advice;', sum(bool(runs(e)) for e in cards), 'run')
print('offered, by tool:', dict(collections.Counter(v for v in offers.values() if v).most_common()))
if '--out' in sys.argv: pathlib.Path(sys.argv[sys.argv.index('--out') + 1]).write_text(json.dumps(dict(count=n, first=first, offers=offers), indent=0), 'utf-8')
