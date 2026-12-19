"""qf-apcompare: the product's `strehl aperture-check` on rig day 12's dense aperture series, subsampled to an
arm geometry at every sampling offset.

    python -I geom.py <exe> <out dir> <variant> [<variant> ...]

Variants (each in both rounds):
  today            the analysis lane's emulation of today's pass (its product_check.py `calib-r<r>-o<k>`):
                   reference f/8 every 2nd position (30 units), arms f/5.6 and f/11 every 5th (75 units) from
                   offset k = 0..4 to the series' end.
  arms:<k>:<n>:<s> arms every k-th position (15 k units), n frames, at every start offset that fits; the
                   reference f/8 every 2nd position at offset 0 and 1 (the survey's cluster is 26 to 30 units
                   apart). <s>: `p` the product's arms (f/5.6 and f/11), `q` f/7.1 alone.
Each run writes <out>/<name>.json and <name>.log (command, output, exit code). Data read only.
"""
import json
import pathlib
import subprocess
import sys

CAP = pathlib.Path('C:/strehl-scratch/impl/rig/caps/day12/aperture')
MAN = json.loads((CAP / 'manifest.json').read_text())
POS = MAN['positions']
RUNS = {(r['round'], r['f_set']): CAP / r['folder'] for r in MAN['runs']}
SETS = {'p': (560, 1100), 'q': (710,)}


def call(exe, out, name, r, ref_offset, arms, arm_windows, arm_stride):
    path = out / (name + '.json')
    if path.exists():
        return
    args = [exe, 'aperture-check', '--reference', '800', '--decodes', '4', '--json', str(path),
            '--arm', '800=%s' % RUNS[(r, 800)],
            '--window', '800=%d..%d' % (POS[ref_offset] - 1, POS[-1] + 1), '--stride', '800=2']
    for f in arms:
        lo, hi = arm_windows
        args += ['--arm', '%d=%s' % (f, RUNS[(r, f)]), '--window', '%d=%d..%d' % (f, lo, hi),
                 '--stride', '%d=%d' % (f, arm_stride)]
    p = subprocess.run(args, capture_output=True, text=True, encoding='utf-8', errors='replace')
    (out / (name + '.log')).write_text(' '.join(args) + '\n' + p.stdout + p.stderr + '\nexit %d\n' % p.returncode,
                                      encoding='utf-8')
    last = p.stderr.strip().splitlines()[-1] if p.stderr.strip() else ''
    print(name, 'exit', p.returncode, last, flush=True)
    if p.returncode != 0:
        raise SystemExit('exit %d in %s' % (p.returncode, name))


def main():
    exe, out = sys.argv[1], pathlib.Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    for v in sys.argv[3:]:
        for r in (1, 2):
            if v == 'today':
                for k in range(5):
                    call(exe, out, 'today-r%d-o%d' % (r, k), r, 0, SETS['p'], (POS[k] - 1, POS[-1] + 1), 5)
            else:
                _, k, n, s = v.split(':')
                k, n = int(k), int(n)
                span = k * (n - 1)
                for o in range(0, len(POS) - span):
                    for ro in (0, 1):
                        call(exe, out, 'arms%d-%d%s-r%d-o%d-ref%d' % (k, n, s, r, o, ro), r, ro, SETS[s],
                             (POS[o] - 1, POS[o + span] + 1), k)


if __name__ == '__main__':
    main()
