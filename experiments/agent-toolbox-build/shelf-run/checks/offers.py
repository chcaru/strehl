"""Two questions a card, asked of a tree: the fault that it answers, and the harm that stands on it.

    python offers.py TREE OUT.json          then  python offers.py --against BEFORE.json AFTER.json

Told for each question: the first tool that is named, the tool that is offered (the line "use(...) loads it"), and whether the card asked
about is offered for its own harm, which no tool may be. --against names each question whose first tool or whose offer changed.
"""
import contextlib, importlib, io, json, os, pathlib, re, sys
if os.environ.get('MEMGUARD'):
    sys.path.insert(0, os.environ['MEMGUARD']); import memguard; memguard.limit(2.5)

if sys.argv[1] == '--against':
    before, after = (json.loads(pathlib.Path(f).read_text('utf-8')) for f in sys.argv[2:4])
    for q in before:
        b, a = before[q], after.get(q)
        if a and (b['first'], b['offered']) != (a['first'], a['offered']):
            print(f"{q}: first {b['first']} -> {a['first']}; offered {b['offered'] or 'none'} -> {a['offered'] or 'none'}")
    sys.exit()
tree = pathlib.Path(sys.argv[1]).resolve()
sys.dont_write_bytecode = True
os.environ.pop('BENCH_SHELF', None)
sys.path.insert(0, str(tree / 'scripts')); importlib.import_module('bench'); S = sys.modules['bench.shelf']
out, bad = {}, 0
for name, e in sorted(S.cards().items()):
    if e.kind != 'tool':
        continue
    harm = next((r['harmed'] for r in e.card.get('ran', []) if r.get('harmed')), e.card.get('fails_on', ''))
    for what, words in (('answers', e.card['answers']), ('harm', re.sub(r'^(made|crop), (harm\(\): )?', '', harm))):
        if not words:
            continue
        with contextlib.redirect_stdout(io.StringIO()) as said:
            got = S.shelf(words)
        offered = re.search(r"use\('([a-z0-9-]+)'\) loads it", said.getvalue())
        tools = [t.name for t in got if t.kind == 'tool']
        out[f'{name}, {what}'] = {'first': tools[0] if tools else None, 'offered': offered[1] if offered else None}
        if what == 'harm' and offered and offered[1] == name:
            bad += 1
            print(f'{name} is offered for its own harm: {words}')
pathlib.Path(sys.argv[2]).write_text(json.dumps(out, indent=1), 'utf-8')
print(len(out), 'questions;', sum(bool(v['offered']) for v in out.values()), 'get an offer;', bad, 'cards offered for their own harm')
