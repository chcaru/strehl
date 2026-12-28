"""The two mended leftovers of the bench taken out in a copy of scripts/: python -B pymut3.py"""
import pathlib, subprocess, sys
S = pathlib.Path('G:/strehl-work/tb-review-engine-recipe/sc/scripts'); T = str(S/'test-bench-given.py')
def run():
    r = subprocess.run([sys.executable, '-B', T], capture_output=True, text=True); return [l[:150] for l in r.stderr.splitlines() if l.startswith(('FAIL', 'ERROR', 'Ran', 'OK'))]
print('none', run())
for name, f, a, b in (('the name lets it off again', 'bench/render.py', 'asked = given.asked(env or {}, command, cwd=cwd) ', "asked = given.asked(env or {}, command, cwd=cwd) if 'strehl' in pathlib.Path(str(command[0])).stem.lower() else None "),
                      ('the words are not read', 'bench/render.py', 'given.asked(env or {}, command, cwd=cwd)', 'given.asked(env or {}, cwd=cwd)'),
                      ('every table counts again', 'bench/given.py', "tables = (s, s.get('merge'), engine.get('settings') if isinstance(engine, dict) else None)", "tables = (s, *s.values(), *(v for t in s.values() if isinstance(t, dict) for v in t.values()))")):
    p = S/f; t = p.read_text('utf-8'); assert t.count(a) == 1, name; p.write_text(t.replace(a, b), 'utf-8')
    try: print(name, run())
    finally: p.write_text(t, 'utf-8')
