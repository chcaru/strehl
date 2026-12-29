"""Try to make `python scripts/asked.py taken` run away again, in made trees, and watch what the whole tree of programs holds.
The outer job of g.py stands over it, so that nothing can be hurt."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import pathlib, random, shutil, subprocess, time
import psutil
T = pathlib.Path('G:/strehl-work/tb-review-find2/trees'); base = T / 'base'
CODE = pathlib.Path('C:/strehl-scratch/impl/wt/tb-review-find2/scripts')
random.seed(5)
def tree(name):
    t = T / name
    if t.exists(): shutil.rmtree(t)
    shutil.copytree(base, t, ignore=shutil.ignore_patterns('__pycache__')); return t
def run(what, new, code=CODE, stop=2400):
    t0, top = time.time(), 0
    p = subprocess.Popen([sys.executable, '-B', str(code / 'asked.py'), 'taken', '--tree', str(new), '--against', str(base)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding='utf-8')
    import threading; said = []
    th = threading.Thread(target=lambda: said.extend(p.communicate())); th.start(); me = psutil.Process(p.pid); end = ''
    while th.is_alive():
        try: top = max(top, sum(q.memory_info().private for q in [me, *me.children(recursive=True)]))
        except psutil.Error: pass
        if time.time() - t0 > stop: end = 'STOPPED BY ME'; p.kill(); break
        time.sleep(.15)
    th.join(); out, err = said
    print(f'{what}: exit {p.returncode} {end}, {time.time()-t0:.0f} s, {top/2**30:.2f} GB at the most\n   err: {err.strip()[-700:]!r}\n   out: {out.strip()[:330]!r}', flush=True)
def table(times, new):
    f = new / 'scripts/bench/asked.txt'; out = []
    for l in f.read_text(encoding='utf-8').splitlines():
        out.append(l)
        if l and l[0] not in '[#' and not l.startswith('say: '):
            w = l.split()
            for n in range(times): out.append(' '.join(x if random.random() < .5 else x + random.choice('bcdfgklmnp') + random.choice('aeiou') + random.choice('kmnprt') for x in w))
    f.write_text('\n'.join(out) + '\n', encoding='utf-8')
which = sys.argv[1:]
if '40' in which: t = tree('big40'); table(40, t); run('forty new lines for each old one', t)
if 'steal' in which:
    t = tree('steal'); f = t / 'scripts/bench/asked.txt'; s = f.read_text(encoding='utf-8')
    held = [l.split(' | ')[0] for g in ('build-set', 'held-1-tasks', 'held-2-tasks') for l in open(base / f'experiments/agent-toolbox-build/find/{g}.txt', encoding='utf-8') if l[0] != '#' and ' | ' in l]
    f.write_text(s.replace('[disk]\n', '[disk]\n' + ''.join(f'{q} please\n{q} now\n' for q in held), 1), encoding='utf-8'); run(f'a lane that takes {len(held)} questions at once', t)
if 'group' in which:
    t = tree('group'); f = t / 'scripts/bench/same-words.txt'; words = sorted({''.join(random.choice('bcdfgklmnprtvz') + random.choice('aeiou') for _ in range(5)) for _ in range(30000)})
    f.write_text(f.read_text(encoding='utf-8') + ' '.join(words) + '\n', encoding='utf-8'); run(f'one line of {len(words)} words that count as the same', t)
if 'unbound' in which:
    t = tree('unbound'); g = t / 'scripts/bench/taken.py'; s = g.read_text(encoding='utf-8')
    for a, b in (("    _bounded(ROOM_GB)\n    try:", '    try:'), ("        if (held := psutil.Process().memory_info().rss / 2 ** 30) > ROOM_GB:", '        if False:'), ('        return Asked(*self._texts(*what))', '        KEPT.append((Asked(*self._texts(*what)), __import__("numpy").ones((3700, 2300), "f4")))\n        return KEPT[-1][0]'), ('class Lines:', 'KEPT = []\n\n\nclass Lines:')):
        assert s.count(a) == 1, a; s = s.replace(a, b)
    st = T / 'steal'; g.write_text(s, encoding='utf-8'); run('the old form (keeps all), no bound', st, t / 'scripts')
    s = s.replace('    try:\n        out, lost', '    _bounded(ROOM_GB)\n    try:\n        out, lost'); g.write_text(s, encoding='utf-8'); run('the old form (keeps all), with the bound', st, t / 'scripts')
