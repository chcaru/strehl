"""Removals in the bench, one at a time, in my copy of the tree; the lane's own seven tests after each. mutpy.py [names]"""
import os, pathlib, re, subprocess, sys, time
R = pathlib.Path(r'G:\strehl-work\tb-review-history-on'); W = R / 'mut-src/scripts'
D, H, O, P = (W / 'bench' / n for n in ('develop.py', 'history.py', 'overlay.py', 'photograph.py'))
M = {'none': None,
 'render-owes': (D, '*render.marks]', ']'), 'kept-says-handed': (D, 'if self.code:                           # its', 'if False:                               # its'),
 'kept-master': (D, "p.master = pathlib.Path(note['master']) if note.get('master') else None", 'pass'), 'bare-carried': (D, "| ({'bare': True} if settings.get('relief_bare') else {})", ''),
 'bare-set': (D, "settings |= {'relief_bare': True} if sets else {}", 'pass'), 'back-layers': (H, "if not took and not (r.act == 'step'", "if not took and not (False and r.act == 'step'"),
 'back-taken': (H, "took = [m for m in redo if m in r.all.get('of', [])] if r.act == 'undo' else []", 'took = []'), 'own-light-twice': (H, 'now(asks[n], redo)', 'now(asks[n])'),
 'way-out': (H, "if 'cannot be read whole' not in said or 'damaged' not in said:", 'if True:'), 'heard': (O, 'ph._heard.append(opened)', 'pass'), 'deep-3': (O, 'DEEP = 6 ', 'DEEP = 2 '),
 'classes': (O, 'if isinstance(what, type) and id(what) not in seen:', 'if False:'), 'slots': (O, "slots = vars(k).get('__slots__', ())", 'slots = ()'), 'modules': (O, "return [vars(m)[n] for m in mine for n in names if n in vars(m)]", 'return []'),
 'finished-owes': (O, 'files.append((w.name, w.path))', 'pass'), 'gone-master': (O, 'if not one.master.is_file():', 'if False:')}
T = [n for n in re.findall(r'def (test_\w+)', (W / 'test-history.py').read_text('utf-8')) if any(k in n for k in ('held_out_of_sight', 'by_a_rule_is_owed', 'photograph_itself', 'owes_after_the_curve', 'render_owes', 'relief_set_here', 'damaged_line', 'stopped_by_hand', 'run_again'))]
K = [] if os.environ.get('ALL') else [a for t in T for a in ('-k', t)]
for name in sys.argv[1:] or M:
    m = M[name]; was = m and m[0].read_bytes()
    if m:
        t = was.decode().replace('\r\n', '\n'); assert t.count(m[1]) == 1, (name, t.count(m[1])); m[0].write_text(t.replace(m[1], m[2]), 'utf-8', newline='\n')
    try: r = subprocess.run([sys.executable, '-B', str(W / 'test-history.py'), *K], capture_output=True, text=True, encoding='utf-8', errors='replace', cwd=W.parent)
    finally:
        if m: m[0].write_bytes(was)
    print(f'{name:18}', (re.findall(r'^(?:OK|FAILED).*', r.stderr, re.M) or [r.stderr[-300:]])[0], sorted(set(re.findall(r'^(?:FAIL|ERROR): (\w+)', r.stderr, re.M))), re.findall(r'Ran \d+ tests? in \S+', r.stderr), flush=True)
