"""cost.py: does the step count bound the work? Tables that a function declares are set to zero each time and count as no step. Folds of
the small made window, doubling, stopped as soon as a plane takes over 0.12 s, so that no dispatch comes near the card's 2 s limit.
Ratios on a busy PC, no timing."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import json, os, pathlib, re, shutil, subprocess, time
G = pathlib.Path('G:/strehl-work/tb-review-s3'); P = 'G:/strehl-work/tb-build-s3/bin/strehl-s3d.exe'
K = pathlib.Path('G:/strehl-work/tb-build-s3/home/store/531e6a02b6ae96ffe5af4cbe'); H = json.loads((K / 'window.json').read_text())
print('planes', len(H['frames']), 'sites', len(H['sites']), 'grid', H['rect'])


def fold(name, text, most=100):
    f = G / 'rules' / 'cost.wgsl'; out = G / 'out' / 'cost'; best = 1e9
    for _ in range(3):
        shutil.rmtree(out, ignore_errors=True)
        cmd = [P, 'window', K, '--filled-by', H['build'][:12], '--out', out]
        if text:
            f.write_text(text, 'utf8'); cmd += ['--rule', f]
        t = time.time()
        try:
            p = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, encoding='utf8', errors='replace', timeout=most)
        except subprocess.TimeoutExpired:
            print(name, 'ENDED BY ME after', most, 's'); return 9e9
        m = re.search(r'planes on the \w+ in ([\d.]+) s, ([\d.]+) s', p.stderr)
        if p.returncode or not m:
            print(name, 'exit', p.returncode, p.stderr[-400:]); return 9e9
        best = min(best, float(m[1]) - float(m[2]))
    steps = re.search(r'(\d+) steps', p.stderr)
    each = best / len(H['frames'])
    print(f'{name:<34} {steps[1] if steps else "-":>5} steps, fold {best:.2f} s, a plane {each * 1e3:.1f} ms, whole program {time.time() - t:.1f} s', flush=True)
    return each


def tables(n):
    lines = '\n'.join(f'var t{i}: A; t{i}[k] = s; s += t{i}[(k + 7u) % 1024u];' for i in range(n))
    return f'alias A = array<f32, 1024>;\nfn bounds(h: Here) -> vec2f {{\nlet k = u32(h.x) % 1024u; var s = h.y;\n{lines}\nif s > 1e9 {{ return vec2f(0.0); }}\nreturn vec2f(1.0);\n}}'


none = fold('no rule', None)
fold('the empty rule', 'fn bounds(h: Here) -> vec2f { return vec2f(1.0); }')
fold('at the cap, products', 'fn bounds(h: Here) -> vec2f {\nvar a = h.x;\n' + 'a = a * 1.0001 + 0.5;\n' * 990 + 'return vec2f(a);\n}')
n = 1
while n <= 256:
    if fold(f'{n} tables of 4 KB', tables(n)) > .12:
        break
    n *= 2
fold('else-if, 1000 deep', 'fn bounds(h: Here) -> vec2f {\nlet b = h.x > 9e9;\nif b {}' + '\nelse if b{}' * 1000 + '\nreturn vec2f(1.0);\n}')
