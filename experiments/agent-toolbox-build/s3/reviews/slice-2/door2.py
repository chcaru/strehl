"""door2.py: slice 2's door. A stub window without its planes: what is let through ends at the missing file, nothing reaches the card."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import json, os, pathlib, shutil, subprocess
G = pathlib.Path('G:/strehl-work/tb-review-s3'); P = 'G:/strehl-work/tb-build-s3/bin/strehl-v3.exe'
S = G / 'stub'; S.mkdir(exist_ok=True)
for n in ('window.json', 'window.sha256'): shutil.copy(G / 'own/all' / n, S)
assert not (S / 'planes.bin').exists()
head = json.loads((S / 'window.json').read_text()); n = head['rect'][2] * head['rect'][3]; (G / 'rules/n.f32').write_bytes(b'\0' * 16 * n)
lost = (G / 'lost-the-device.wgsl').read_text()
vote = lost.replace('fn bounds(h: Here) -> vec2f', 'fn vote(h: Here) -> f32').replace('vec2f(0.0)', '0.0').replace('vec2f(1.0)', '1.0')
V = 'fn vote(h: Here) -> f32 {{ {} return 1.0; }}'; B = 'fn bounds(h: Here) -> vec2f {{ {} return vec2f(1.0); }}'
reads = lambda k: 'var a = 0.0; ' + 'a += field(N, h); ' * k + 'if a > 9.0 { return %s; } '
T = {'lost the device, as it was': lost, 'the same as a vote': vote,
     'eight 256-byte tables in a vote': V.format(' '.join(f'var t{i}: array<f32, 64>; t{i}[u32(h.x) % 64u] = h.y; if t{i}[u32(h.y) % 64u] > 1e9 {{ return 0.0; }}' for i in range(8))),
     '40 reads in the vote and 40 in the bounds': V.format(reads(40) % '0.0') + '\n' + B.format(reads(40) % 'vec2f(0.0)'),
     '70 reads only where h.weight > 0': V.format('if h.weight > 0.0 { ' + reads(70) % '0.0' + '}'),
     'a loop in a vote': V.format('loop { if h.x > 1.0 { break; } }'), 'a vote that keeps a count': 'var<workgroup> c: u32;\n' + V.format('c += 1u;'),
     'stats from a vote': V.format('atomicAdd(&stats[0], 1u);'), 'work from a vote': V.format('work[0] = 1.0;'),
     'bounds asks h.detail': B.format('if h.detail > 2.0 { return vec2f(0.0); }'), 'bounds asks h.weight by a pointer': 'fn g(p: ptr<function, Here>) -> f32 { return (*p).weight; }\n' + B.format('var q = h; if g(&q) > 0.0 { return vec2f(0.0); }'),
     'bounds copies h and reads it': B.format('let q = h; if q.weight > 0.0 { return vec2f(0.0); }'),
     'its own rule_share': 'fn rule_share(v: f32) -> f32 { return v; }\n' + V.format(''),
     'let through: 60 reads where h.weight > 0': V.format('if h.weight > 0.0 { ' + reads(60) % '0.0' + '}')}
for name, text in T.items():
    if pathlib.Path('C:/strehl-scratch/impl/locks/quiet.flag').exists(): raise SystemExit('the quiet flag stands')
    f = G / 'rules/d.wgsl'; f.write_text(text)
    p = subprocess.run([P, 'window', str(S), '--as-filled', '--on', 'card', '--filled-by', head['build'], '--out', str(G / 'out/door'), '--rule', str(f)] + (['--field', f'n={G}/rules/n.f32'] if 'field(' in text else []), capture_output=True, text=True, encoding='utf8', errors='replace', timeout=60)
    tail = [l for l in p.stderr.splitlines() if l.strip()]; at = next((i for i, l in enumerate(tail) if l.startswith('Error')), len(tail) - 1)
    print(f'{name}: exit {p.returncode} | ' + ' '.join(tail[at:at + 5])[:330].replace(str(G), 'G'), flush=True)
