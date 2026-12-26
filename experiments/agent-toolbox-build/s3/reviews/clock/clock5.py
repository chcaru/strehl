"""clock5.py <own|steps|values|stop>: my own probes of the clock alone (36a83930e), through the program.
steps: two texts of the same number of steps, one through its own memory and one of products, so that both go in pieces of the
same size and wait as often. What the card's clock says that they differ by must be what the wall says over 182 planes."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
sys.stdout.reconfigure(encoding='utf8')
import hashlib, json, pathlib, re, shutil, subprocess, time
import numpy as np
G = pathlib.Path('G:/strehl-work/tb-review-s3'); FLAG = pathlib.Path('C:/strehl-scratch/impl/locks/quiet.flag')
MAIN, V4 = 'G:/strehl-work/help-run/bin/strehl-main-4abc586fd.exe', 'G:/strehl-work/tb-build-s3/bin/strehl-v4.exe'
SCARAB = pathlib.Path('G:/strehl-work/tb3-window/store3/scarab')


def run(program, folder, text=None, arrays={}, more=(), name='r'):
    """Exit, what it said, the hash of all that it left."""
    if FLAG.exists(): raise SystemExit('the quiet flag stands')
    head = json.loads((folder / 'window.json').read_text()); out = G / 'out' / 'c5'; shutil.rmtree(out, ignore_errors=True)
    cmd = [program, 'window', str(folder), '--filled-by', head['build'], '--out', str(out), *more]
    if '--on' not in more: cmd += ['--on', 'card']
    if text: f = G / 'rules' / f'{name}.wgsl'; f.write_text(text); cmd += ['--rule', str(f)]
    for k, v in arrays.items(): f = G / 'rules' / f'{k}.f32'; f.write_bytes(v.astype('<f4').tobytes()); cmd += ['--field', f'{k}={f}']
    t = time.time(); p = subprocess.run(cmd, capture_output=True, text=True, encoding='utf8', errors='replace'); t = time.time() - t
    left = {str(a.relative_to(out)): hashlib.sha256(a.read_bytes()).hexdigest()[:12] for a in sorted(out.rglob('*')) if a.is_file()} if out.exists() else {}
    return p.returncode, p.stdout + p.stderr, left, t


def light(left): return {k: v for k, v in left.items() if not k.endswith('.json')}


def told(said):
    each = re.search(r"([\d.]+) s for each of (\d+) planes", said); fold = re.search(r'folded .*? in ([\d.]+) s, ([\d.]+) s of it reading', said)
    steps = re.search(r'(\d+) steps a pixel', said)
    return int(steps[1]), float(each[1]), int(each[2]), float(fold[1]) - float(fold[2])


def bounds(body): return f'fn bounds(h: Here) -> vec2f {{\n{body}\nreturn vec2f(1.0);\n}}\n'
own = lambda n: bounds('var a = h.x; var v: array<f32, 32>;\n' + 'v[i32(a * 977.0) & 31] = a; a = fract(a * 1.7 + v[i32(a * 331.0) & 31]);\n' * n + 'if a > 9.0 { return vec2f(0.0); }')
prod = lambda n: bounds('var a = h.x;\n' + 'a = a * 0.9991 + 0.37;\n' * n + 'if a > 1e9 { return vec2f(0.0); }')


def steps():
    # As many steps as fit: found at the door alone (a stub without planes), then three rounds of each, by turns.
    def count(text):
        code, said, left, t = run(V4, G / 'own/all', text); return int(re.search(r'(\d+) steps a pixel', said)[1]) if not code else said[-300:]
    a, b = count(own(10)), count(own(20)); print('own memory, 10 and 20 lines:', a, b, flush=True)
    c, d = count(prod(10)), count(prod(20)); print('products, 10 and 20 lines:', c, d, flush=True)
    if not all(isinstance(x, int) for x in (a, b, c, d)): return
    for goal in (1000, 3900):
        A, B = own(int((goal - (2 * a - b)) / ((b - a) / 10))), prod(int((goal - (2 * c - d)) / ((d - c) / 10)))
        got = {'own': [], 'prod': []}
        for _ in range(3):
            for k, t in (('own', A), ('prod', B)):
                code, said, left, _t = run(V4, SCARAB, t)
                if code: print(k, 'exit', code, said[-400:]); return
                got[k].append(told(said))
        print(goal, got, flush=True)
        x, y = (min(g[3] for g in got[k]) for k in ('own', 'prod')); n = got['own'][0][2]
        cx, cy = (min(g[1] for g in got[k]) for k in ('own', 'prod'))
        print(f'   {goal} steps: by the wall own memory is {(x - y) / n * 1e3:.2f} ms a plane dearer, by the clock of the trial {(cx - cy) * 1e3:.2f}', flush=True)


def values():
    """Cheap in the trial, dearer in the fold, with no branch: at plane 0 every sample reads one place of the array, later each another."""
    h = json.loads((SCARAB / 'window.json').read_text())['rect']; rng = np.random.default_rng(2); arr = rng.random((2 * h[3], 2 * h[2]), 'f4')
    line = 's += field(N, q); q.x = {x}.0 + fract(q.x * M * 0.377 + s) * 2000.0; q.y = {y}.0 + fract(q.y * M * 0.613 + s) * 1800.0;\n'.replace('{x}', str(2 * h[0])).replace('{y}', str(2 * h[1]))
    body = lambda m, s: 'var q = h; var s = 0.0;\n' + line.replace('+ s)', s).replace('M', m) * 38 + 'if s > 1e9 { return vec2f(0.0); }'
    for name, t in (('far in the fold alone', body('h.plane', '* 1.0)')), ('far in both', body('(h.plane + 31.0)', '* 1.0)')), ('near in both', body('(h.plane * 0.0)', '* 1.0)'))):
        r = [run(V4, SCARAB, bounds(t), {'n': arr}) for _ in range(2)]
        print(name, [told(a[1]) if not a[0] else a[1][-300:] for a in r], flush=True)


def ownwin():
    W = G / 'own/all'
    for on in ('card', 'processor'):
        for name, more in (('defaults', ()), ('haze', ('--set', 'STREHL_PYRAMID_COARSE_EVIDENCE=relative-contrast')), ('no gate', ('--without', 'gate')), ('join untied', ('--set', 'STREHL_PYRAMID_ONE_EXPOSURE=untied'))):
            a, b = (run(p, W, more=('--on', on, *more)) for p in (MAIN, V4))
            print(on, name, 'exit', a[0], b[0], 'SAME' if a[2] and light(a[2]) == light(b[2]) else 'OTHER', light(b[2]) or b[1][-250:], flush=True)
    a, b = (run(p, SCARAB) for p in (MAIN, V4)); print('scarab, card', 'SAME' if a[2] and light(a[2]) == light(b[2]) else 'OTHER', light(b[2]), flush=True)
    r = run(V4, W, bounds('')); a = run(V4, W); print('a rule that admits all: ', 'SAME as no rule' if light(r[2]) == light(a[2]) else 'OTHER', light(r[2]), flush=True)
    r = run(V4, W, bounds('if h.plane == 58.0 { return vec2f(0.0); }')); print('control, one plane kept out:', 'SAME' if light(r[2]) == light(a[2]) else 'other', light(r[2]), flush=True)


def stop():
    W = G / 'own/all'; before = light(run(V4, SCARAB)[2])
    for m in ('0.03', '0.06', '0.09', '0.12', '0.15'):
        code, said, left, t = run(V4, SCARAB, own(75), more=('--rule-minutes', m)); print(f'--rule-minutes {m}: exit {code}, {t:.1f} s, left {left} |', [l for l in said.splitlines() if 'Error' in l or 'rule was not' in l][:2], flush=True)
    print('the fold after it: ', 'the same bytes' if light(run(V4, SCARAB)[2]) == before else 'OTHER BYTES', flush=True)
    for m in ('0', '-1', 'nan', 'inf', '180.1', '1e-300', 'x', '180'):
        code, said, left, t = run(V4, W, bounds(''), more=('--rule-minutes=' + m,)); print(f'--rule-minutes={m}: exit {code}, left {len(left)} |', next((l for l in said.splitlines() if 'rror' in l), 'done')[:200], flush=True)
    code, said, *_ = run(V4, W, more=('--rule-minutes', '5')); print('without a rule: exit', code, said.strip()[:160].replace('\n', ' '))
    for on in ('processor', 'both'):
        code, said, left, t = run(V4, W, bounds(''), more=('--on', on)); print(on, 'with a rule: exit', code, next((l for l in said.splitlines() if 'rror' in l), 'done')[:200], flush=True)


{'own': ownwin, 'steps': steps, 'values': values, 'stop': stop}[sys.argv[1]]()
