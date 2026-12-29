"""Steals by lot: a kept question without one of its words, laid in under another call by lot. Those that do steal (asked of the search itself,
without taken.py) are the plants: ten, one at a time, and then all in one tree."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import pathlib, random, re, subprocess
T = pathlib.Path('G:/strehl-work/tb-review-find2/trees'); base, lane = T / 'base', T / 'lane'
CODE = 'C:/strehl-scratch/impl/wt/tb-review-find2/scripts/asked.py'
sys.path.insert(0, str(base / 'scripts'))
import bench
from bench import asked
sys.path.insert(0, str(pathlib.Path(CODE).parent))
H = sys.modules['bench.help']; cards = [(n, f'{s}, {m}', l) for k, n, s, m, l in H._cards() if k != 'word']
text = (base / 'scripts/bench/asked.txt').read_text(encoding='utf-8'); same = (base / 'scripts/bench/same-words.txt').read_text(encoding='utf-8')
rows = []
for n in ('build-set', 'held-1-tasks', 'held-1-own', 'held-2-tasks', 'held-2-own'):
    for l in (base / f'experiments/agent-toolbox-build/find/{n}.txt').read_text(encoding='utf-8').splitlines():
        if l and l[0] != '#': q, c, *_ = l.split(' | '); rows.append((q, c.split()))
def first(a, q):
    how, _, calls = asked.read(a.ask(q)); return 'nothing fits' if how in ('nothing', 'outside') else calls[0][1]
old = asked.Asked(cards, text, same); rnd = random.Random(41); rnd.shuffle(rows); calls = [n for n in old.kept if not n.startswith('- ')]; found = []; tried = 0
for q, right in rows:
    if first(old, q) not in right or len(q.split()) < 4: continue
    w = q.split(); del w[rnd.randrange(len(w))]; way = ' '.join(w).strip(' ?.'); to = rnd.choice([c for c in calls if c not in right]); tried += 1
    new = text.replace(f'[{to}]\n', f'[{to}]\n{way}\n', 1); got = first(asked.Asked(cards, new, same), q)
    if got not in right: found.append((q, to, way, first(old, q), got))
    if len(found) == 10: break
print(f'{tried} laid in by lot, {len(found)} steal', flush=True)
f = lane / 'scripts/bench/asked.txt'; was = f.read_bytes()
def ask(some):
    t = text
    for q, to, way, *_ in some: t = t.replace(f'[{to}]\n', f'[{to}]\n{way}\n', 1)
    f.write_text(t, encoding='utf-8')
    try: r = subprocess.run([sys.executable, '-B', CODE, 'taken', '--tree', str(lane), '--against', str(base)], capture_output=True, text=True, encoding='utf-8')
    finally: f.write_bytes(was)
    lost = r.stdout.partition('\nLOST')[2].partition('\n\n')[0]; good = 0
    for q, to, way, a, b in some:
        part = lost.partition(f'"{q}"')[2].partition('\n  "')[0]; ok = bool(part) and way in part; good += ok
        print(f'  {"named with its line" if ok else "question named, line not" if part else "NOT NAMED"}: {a} -> {b} by [{to}] {way!r}', flush=True)
        if not ok: print('     ', part.strip()[:600] or r.stderr[-300:])
    return good, r.returncode
print('one at a time:', sum(ask([p])[0] for p in found), 'of', len(found), flush=True)
print('all in one tree:', ask(found), 'of', len(found))
