"""After the author's answer, question 3: breakages of the floor and of the hole's repair that its own table does not have.   python mutate2.py
Each is compiled in a copy of f7ac62375 outside the repository and run against the 36 hot-site tests there."""
import pathlib
import re
import subprocess

S = pathlib.Path('C:/strehl-scratch/impl/qf-review-hotguard')
W = pathlib.Path('G:/strehl-work/qf-review-hotguard/src/crates/strehl-core/src')
raw = (S / 'v2-hot-sites.rs').read_bytes()
src = raw.decode('utf-8').replace('\r\n', '\n')
(W / 'hot-sites-tests.rs').write_bytes((S / 'v2-tests.rs').read_bytes())
R = 'let ratio = ground.max(of_lamp(CfaPlane::rggb_at(x, y)) / of_lamp(plane));'
M = {
    'floor: the two colours the wrong way round': (R, 'let ratio = ground.max(of_lamp(plane) / of_lamp(CfaPlane::rggb_at(x, y)));'),
    'floor: the lesser of the two, not the greater': (R, R.replace('.max(', '.min(')),
    'floor: red and blue of the lamp swapped': ('CfaPlane::R => lamp[0],\n        CfaPlane::B => lamp[2],', 'CfaPlane::R => lamp[2],\n        CfaPlane::B => lamp[0],'),
    'floor: the lamp alone, the ground left out': (R, 'let ratio = 0.0 * ground + of_lamp(CfaPlane::rggb_at(x, y)) / of_lamp(plane);'),
    'floor: gains taken for the colour': ('g.map(|g| 1.0 / g)', 'g.map(|g| g)'),
    'floor: only at red and blue sites': (R, 'let ratio = if green { ground } else { ground.max(of_lamp(CfaPlane::rggb_at(x, y)) / of_lamp(plane)) };'),
    'floor: the noise not multiplied': ('sigma += ratio * noise.sigma(plane, around.max(0.0)) / 8.0;', 'sigma += ground * noise.sigma(plane, around.max(0.0)) / 8.0;'),
    'hole: a sample with no ring set to black': ('return v as u16;\n        };', 'return f.black as u16;\n        };'),
    'hole: three plain neighbours are enough': ('if n < 4 {', 'if n < 3 {'),
    'hole: six plain neighbours are needed': ('if n < 4 {', 'if n < 6 {'),
    'hole: hot neighbours counted as plain': ('if hot >> i & 1 == 0 {', 'if hot >> i & 1 == 0 || true {'),
}
for n, (a, b) in M.items():
    assert src.count(a) == 1, (n, src.count(a))
with open(S / 'breakages2.txt', 'w') as out:
    try:
        for n, (a, b) in M.items():
            (W / 'hot-sites.rs').write_bytes(src.replace(a, b).encode())
            subprocess.run(['C:/Program Files/Git/bin/bash.exe', str(S / 'cargo2.sh'), str(S / 'mut2.log'), 'test', '--locked', '--jobs', '6', '-p', 'strehl-core', '--lib', 'hot_sites', '--', '--test-threads', '6'], capture_output=True)
            t = (S / 'mut2.log').read_text(encoding='utf-8', errors='replace')
            f = sorted(set(re.findall(r'test (\S+) \.\.\. FAILED', t)))
            r = re.search(r'test result.*?ignored', t)
            print('%-48s compiled %s; %s; %s' % (n, 'Compiling strehl-core' in t, r.group(0) if r else 'NO RESULT', ', '.join(x.split('::')[-1] for x in f) or 'NOTHING FAILS'), file=out, flush=True)
    finally:
        (W / 'hot-sites.rs').write_bytes(raw)
print('done')
