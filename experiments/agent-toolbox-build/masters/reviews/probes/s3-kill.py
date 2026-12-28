"""Takes each cure out of a copy of 68e2c605f and asks the lane's set by itself, then my 23 old removals."""
import kill as K, os, re, sys, subprocess, shutil, ast, pathlib
COPY, TREE = K.COPY, K.TREE; env = {k: v for k, v in os.environ.items() if k not in ('BENCH_PROGRAM', 'BENCH_LOCKS')}
CURES = [('colour: never tinted', 'lies_on', "> TINT\n", "> 9\n"), ('colour: only red asked', 'lies_on', "abs(n[c] / n['light'] - 1) for c in ('red', 'blue')", "abs(n[c] / n['light'] - 1) for c in ('red',)"), ('colour: only blue asked', 'lies_on', "abs(n[c] / n['light'] - 1) for c in ('red', 'blue')", "abs(n[c] / n['light'] - 1) for c in ('blue',)"), ('colour: line three times as wide', 'lies_on', 'TINT = .006', 'TINT = .018'), ('colour: line at .2 %', 'lies_on', 'TINT = .006', 'TINT = .002'), ('colour: the late answer gone', 'lies_on', "    if tinted:   ", "    if False and tinted:   "), ('colour: the early answer gone', 'lies_on', "if tinted and kind(", "if False and kind("),
    ('share: range', 'mix', 'or not 0 <= h[3] <= 1', ''), ('share: a number', 'mix', 'not all(isinstance(v, numbers.Real) for v in h[:4]) or', ''), ('share: x, y', 'mix', 'if not np.isfinite(h[:3]).all() or h[2] < 0:', 'if False:'), ('mask of 0 and 1', 'mix', 'a.max() == 1:', 'a.max() == -1:'), ('back: words', 'mix', "if back is not None and given is None:", 'if False:'),
    ('animal: the refusal', 'pieces', "if a.ndim != 2 or a.dtype != np.uint8 and not (np.isfinite(a).all() and a.min() >= 0 and a.max() <= 1):", 'if False:'), ('animal: divided by 255', 'pieces', "/ (255 if a.dtype == np.uint8 and a.max() > 1 else 1)", '/ 1'), ('animal: 0 and 1 in 8 bits', 'pieces', "a.dtype == np.uint8 and a.max() > 1", 'a.dtype == np.uint8'),
    ('page: sharpened', 'lies_on', 'sharpened by 10 % or blurred', 'made'), ('page: black ground', 'lies_on', 'Speak for black ground', 'Speak for ground'), ('page: one animal', 'lies_on', 'they were set on one animal, the green scarab.', 'they hold.'), ('page: camera wants filled_by', 'lies_on', ' One that wants camera= wants this too.', ''), ('folder told once', 'closed', "    if tell and not given and not _told:", "    if tell and not given:"), ('folder told', 'closed', "    if tell and not given and not _told:", "    if False:")]
if COPY.exists(): sys.exit('copy exists')
for a in ('scripts', 'shelf'): shutil.copytree(TREE / a, COPY / a, ignore=shutil.ignore_patterns('__pycache__'))
(COPY / 'crates/strehl-cli/src').mkdir(parents=True)
for n in ('switches.toml', 'lib.rs'): shutil.copy(TREE / 'crates/strehl-cli/src' / n, COPY / 'crates/strehl-cli/src' / n)
def run(t, *a): return subprocess.run([sys.executable, '-B', str(COPY / f'scripts/test-{t}.py'), *a], capture_output=True, text=True, encoding='utf-8', errors='replace', env=env)
SETS = {'lies_on': ('LiesOns', 'Lines', 'Told'), 'mix': ('Mixes', 'Lines'), 'pieces': ('PiecesOf',), 'first_look': ('FirstLooks',), 'closed': ('Told',)}
r = run('bench-masters', *sorted({c for v in SETS.values() for c in v})); print('as it is:', r.stderr.strip().splitlines()[-3:], flush=True)
def one(tag, f, old, new, sets=('bench-masters',)):
    p = COPY / f'scripts/bench/{f}.py'; b = p.read_bytes(); s = b.decode().replace('\r\n', '\n')
    if s.count(old) < 1: print('NOT FOUND', tag, f, old[:90].replace('\n', '|'), flush=True); return
    p.write_text(s.replace(old, new, 1), 'utf-8', newline='\n'); fell = []
    for t in sets:
        r = run(t, *(() if tag != 'old' else ('-f',)), *SETS[f]); fell += re.findall(r'^(?:FAIL|ERROR): (\S+)', r.stderr, re.M) or ([t + ' load'] if r.returncode else [])
    p.write_bytes(b); print('SEEN  ' if fell else 'MISSED', tag, f, '|', old[:70].replace('\n', '|'), '->', new[:40].replace('\n', '|'), '| by', len(fell), fell[:3], flush=True)
for tag, f, o, n in CURES: one(tag, f, o, n, ('bench-masters',))
for f, o, n in K.MINE: one('old', f, o, n)
