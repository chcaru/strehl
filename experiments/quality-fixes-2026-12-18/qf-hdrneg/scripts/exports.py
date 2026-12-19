"""Lane qf-hdrneg: run a list of exports with a given build of the `qf-hdrneg-export` example.

usage: exports.py <exe> <arm> <subject>:<settings>[,<settings>...] ...

<arm>: base, unset, pass or odd. For base and unset the switch is removed from the environment; pass
and odd set STREHL_HDR_CURVE_NEGATIVE. Outputs go to C:\\strehl-scratch\\impl\\qf-hdrneg\\exports\\<arm>\\
as <subject>-<settings>.<ext>. Every run's exit code, wall time and SHA-256 are appended to
exports\\ledger.tsv. Refuses to start while the quiet flag exists or the probe shows wow other than 0.
"""
import hashlib
import os
import pathlib
import subprocess
import sys
import time

SCRATCH = pathlib.Path(r'C:\strehl-scratch\impl\qf-hdrneg')
MASTERS = {
    'moth': r'C:\Users\chris\Pictures\Strehl\strehl-1796662060204-26336-0\master.tiff',
    'green-gold-scarab': r'C:\strehl-scratch\impl\restack\green-gold-scarab\master.tiff',
    'green-gold-scarab-lib': r'C:\Users\chris\Pictures\Strehl\strehl-1796517716087-30520-0\master.tiff',
    'green-scarab': r'C:\strehl-scratch\impl\restack\green-scarab\master.tiff',
    'glitter-weevil': r'C:\strehl-scratch\impl\restack\glitter-weevil\master.tiff',
    'dragonfly': r'C:\strehl-scratch\impl\restack\dragonfly\master.tiff',
}
EXT = {'hdr': 'avif', 'web': 'avif', 'sdr-web': 'avif', 'sdr-full': 'tiff'}


def probe():
    out = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File',
                          r'C:\strehl-scratch\impl\root\idle.ps1'], capture_output=True, text=True).stdout
    return out.strip()


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 22), b''):
            h.update(chunk)
    return h.hexdigest()


def main():
    exe, arm = sys.argv[1], sys.argv[2]
    jobs = []
    for spec in sys.argv[3:]:
        subject, settings = spec.split(':')
        for s in settings.split(','):
            jobs.append((subject, s))
    outdir = SCRATCH / 'exports' / arm
    outdir.mkdir(parents=True, exist_ok=True)
    ledger = SCRATCH / 'exports' / 'ledger.tsv'
    env = dict(os.environ)
    env.pop('STREHL_HDR_CURVE_NEGATIVE', None)
    if arm.split('-')[0] in ('pass', 'odd'):
        env['STREHL_HDR_CURVE_NEGATIVE'] = arm.split('-')[0]
    for subject, s in jobs:
        if pathlib.Path(r'C:\strehl-scratch\impl\locks\quiet.flag').exists():
            print('quiet flag present; stopping')
            return 3
        p = probe()
        if 'wow=0' not in p:
            print(f'probe {p}; not starting')
            return 4
        recipe_subject = subject.removesuffix('-lib')
        out = outdir / f'{subject}-{s}.{EXT[s]}'
        cmd = [exe, MASTERS[subject], str(SCRATCH / 'recipes' / f'{recipe_subject}.json'),
               str(SCRATCH / 'settings' / f'{s}.json'), str(out)]
        t = time.time()
        r = subprocess.run(cmd, env=env, capture_output=True, text=True)
        wall = time.time() - t
        digest = sha(out) if out.exists() else '-'
        (outdir / f'{subject}-{s}.report.json').write_text(r.stdout)
        if r.stderr:
            (outdir / f'{subject}-{s}.stderr.txt').write_text(r.stderr)
        line = f'{time.strftime("%Y-%m-%dT%H:%M:%S")}\t{arm}\t{subject}\t{s}\texit {r.returncode}\t{wall:.0f} s\t{digest}\t{p}\t{exe}'
        print(line, flush=True)
        with open(ledger, 'a') as f:
            f.write(line + '\n')
        if r.returncode != 0:
            print(r.stderr[-2000:])
            return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
