"""qf-review-apcompare: the reviewer's own mutations of the lane's engine code; each applied alone, the
engine's aperture-check tests run (debug), the file written back byte for byte (SHA-256 checked).

    python -I mutate.py
"""
import hashlib
import pathlib
import subprocess

WT = pathlib.Path(r'C:\strehl-scratch\impl\wt\qf-review-apcompare')
F = WT / 'crates' / 'strehl-cli' / 'src' / 'aperture-check-cmd.rs'
LOGS = pathlib.Path(r'C:\strehl-scratch\impl\qf-review-apcompare\logs')
MUT = [
    ('R1 the frames error four times too small (jackknife variance / 16)',
     '    (n - 1.0) / n * v.iter().map(|x| (x - m).powi(2)).sum::<f64>()',
     '    (n - 1.0) / n / 16.0 * v.iter().map(|x| (x - m).powi(2)).sum::<f64>()'),
    ('R2 the words use the tiles error only, not the whole error',
     '                .map(|c| (c.fine, c.error()))\n        }\n    };\n    if !compared',
     '                .map(|c| (c.fine, c.fine_error))\n        }\n    };\n    if !compared'),
    ('R3 the standing kept only when no arm reads more than it',
     '    if tied.contains(&reference) {',
     '    if tied.contains(&reference) && compared.iter().all(|c| !c.measured || c.fine <= 1.0) {'),
    ('R4 the jackknife refits with free ring widths (held = None)',
     '            let fits = fit_arm_with(arm, &kept, tiles, Some(held));',
     '            let fits = fit_arm_with(arm, &kept, tiles, None.filter(|_: &&[TileFit]| !held.is_empty()));'),
]
import sys
TAG = 'mut2-R%d' if len(sys.argv) > 1 else 'mut-R%d'
PICK = [int(x) for x in sys.argv[1:]] or [1, 2, 3, 4]
orig = F.read_bytes()
h0 = hashlib.sha256(orig).hexdigest()
out = []
for i, (name, a, b) in [m for m in enumerate(MUT, 1) if m[0] in PICK]:
    text = orig.decode('utf-8')
    if '\r\n' in text:
        a, b = a.replace('\n', '\r\n'), b.replace('\n', '\r\n')
    assert text.count(a) == 1, name
    F.write_bytes(text.replace(a, b).encode('utf-8'))
    try:
        p = subprocess.run([r'C:\Program Files\Git\bin\bash.exe', r'C:\strehl-scratch\impl\qf-review-apcompare\cargo.sh', TAG % i,
                            'test', '--locked', '-p', 'strehl-cli', '--lib', '--', 'aperture_check_cmd'],
                           stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
        body = (LOGS / ((TAG % i) + '.log')).read_text(encoding='utf-8', errors='replace')
        failed = [l.split()[1] for l in body.splitlines() if l.startswith('test ') and l.endswith('FAILED')]
        out.append(TAG.split('-')[0] + ' %s: exit %d, Compiling seen %s, failed %s' % (name, p.returncode,
                                                                 'Compiling strehl-cli' in body, failed))
    finally:
        F.write_bytes(orig)
        assert hashlib.sha256(F.read_bytes()).hexdigest() == h0
    print(out[-1], flush=True)
with open(r'C:\strehl-scratch\impl\qf-review-apcompare\mutate.txt', 'a') as fh:
    fh.write('\n'.join(out) + '\n')
