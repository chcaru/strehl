"""Round eight: faults planted in a copy, one at a time, and which of the lane's own tests tells it. `hang`: ended by its own handle after 100 s. Then the mend of the false word."""
import os, pathlib, re, subprocess, sys, time, psutil
S = pathlib.Path(r'G:\strehl-work\tb-review-stackrecipe'); f = S / 'cut8/scripts/bench/withstack_lay.py'; true = f.read_text('utf-8')
A = 'left = _back(root, part if mine else None, wrote, first, made)'; B = 'if isinstance(why, OSError) and (there := look.laid(part, at, wrote)):'
L, X = '        last = time.monotonic() >= end\n', 'not in (5, 32) or last:'
WAYS = {'as it is': [], 'tries once': [(X, 'not in (5, 32) or True:')], 'never ends': [(X, 'not in (5, 32):')], 'asked after the try (round seven)': [(X, 'not in (5, 32) or time.monotonic() >= end:')],
        'last is set after the try': [(L, '        last = False\n'), ('        except OSError as why:\n            if getattr', '        except OSError as why:\n            last = time.monotonic() >= end\n            if getattr')],
        'ten seconds': [('time.monotonic() + 2', 'time.monotonic() + 10')], 'the word of laid() is not asked': [(B, 'if False:')],
        'THE MEND: gone is asked before the cleaning': [(A, 'gone, ' + A.replace(' = ', ' = not os.path.lexists(part), ', 1)), (B, B.replace('OSError) and', 'OSError) and gone and'))]}
which = sys.argv[1:] or list(WAYS)
for name in WAYS:
    if not any(w in name for w in which): continue
    text = true
    for a, b in WAYS[name]: assert text.count(a) == 1, (name, a); text = text.replace(a, b)
    if text.count('\n') != true.count('\n'): text = text.replace('line 227  os.utime', f'line {227 + text.count(chr(10)) - true.count(chr(10))}  os.utime')
    f.write_text(text, 'utf-8', newline='\n'); t = time.monotonic(); log = open(S / 'r8-cut-one.log', 'w+', encoding='utf-8', errors='replace')
    p = subprocess.Popen([sys.executable, '-B', str(S / 'cut8/scripts/test-bench-withstack.py'), '-v', '-k', 'test_o_', '-k', 'test_w_the_laying', '-k', 'test_v_the_head'], stdout=log, stderr=log); most = 0; hang = ''
    while p.poll() is None:
        time.sleep(.5)
        try: most = max(most, psutil.Process(p.pid).memory_info().private / 1e9)
        except psutil.Error: pass
        if time.monotonic() - t > 240 or most > 3: hang = f'HANG, ended by me after {time.monotonic() - t:.0f} s at {most:.1f} GB'; p.kill(); p.wait()
    log.seek(0); r = log.read()
    print(f'{name:<45}', re.findall(r'^(Ran.*|OK.*|FAILED.*)$', r, re.M), sorted(set(re.findall(r'^(?:FAIL|ERROR): (\w+)', r, re.M))), hang, (r.strip().splitlines()[-1][:90] if hang else ''), flush=True)
f.write_text(true, 'utf-8', newline='\n')
