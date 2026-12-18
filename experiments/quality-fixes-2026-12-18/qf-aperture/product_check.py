"""qf-aperture: the product's own `strehl aperture-check` on the day 12 series, densely and as the calibration samples.

    python -I product_check.py run       every variant below (JSON and logs in scratch check/)
    python -I product_check.py report    results/product-check.json and a printed table

Binary: this worktree's `target/release/strehl.exe` (built `--locked` from 560a0788d, no change to the code).
Variants:
- dense-r1, dense-r2: all 33 positions (15 units apart) of every aperture of one round, f/8 the reference.
- calib-r<r>-o<k>: the calibration's sampling. Reference: f/8 of round r, every 2nd position (30 units apart, as
  the survey's dense cluster, 26 to 30 units); arm: f/5.6 of the same round, every 5th position from offset k
  (75 units apart, 7 frames over 450 units, as the calibration's arms: 9 frames 72 units apart). f/11 likewise.
- swap: the arms of one round against the f/8 reference of the other round (subject drift of about 2 px
  between rounds is far under a 128 px tile).
"""
import json
import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
EXE = pathlib.Path('C:/strehl-scratch/impl/wt/qf-aperture/target/release/strehl.exe')
CAP = pathlib.Path('C:/strehl-scratch/impl/rig/caps/day12/aperture')
OUT = pathlib.Path('C:/strehl-scratch/impl/qf-aperture/check')
POS = json.loads((CAP / 'manifest.json').read_text())['positions']
RUNS = {(r['round'], r['f_set']): CAP / r['folder'] for r in json.loads((CAP / 'manifest.json').read_text())['runs']}


def run(name, ref, arms, windows=(), strides=()):
    out = OUT / (name + '.json')
    if out.exists():
        return
    args = [str(EXE), 'aperture-check', '--reference', '800', '--decodes', '2', '--json', str(out),
            '--arm', '800=%s' % ref]
    for f, d in arms:
        args += ['--arm', '%d=%s' % (f, d)]
    for w in windows:
        args += ['--window', w]
    for s in strides:
        args += ['--stride', s]
    p = subprocess.run(args, capture_output=True, text=True, encoding='utf-8', errors='replace')
    (OUT / (name + '.log')).write_text(' '.join(args) + '\n' + p.stdout + p.stderr + '\nexit %d\n' % p.returncode,
                                      encoding='utf-8')
    print(name, 'exit', p.returncode, p.stdout.strip()[-200:], flush=True)
    assert p.returncode == 0


def variants():
    v = []
    for r in (1, 2):
        v.append(('dense-r%d' % r, RUNS[(r, 800)], [(f, RUNS[(r, f)]) for f in (560, 630, 710, 1100)], (), ()))
    for r in (1, 2):
        for k in range(5):
            lo = POS[k] - 1
            v.append(('calib-r%d-o%d' % (r, k), RUNS[(r, 800)], [(560, RUNS[(r, 560)]), (1100, RUNS[(r, 1100)])],
                      ['560=%d..%d' % (lo, POS[-1] + 1), '1100=%d..%d' % (lo, POS[-1] + 1)],
                      ['800=2', '560=5', '1100=5']))
    for r in (1, 2):
        o = 3 - r
        v.append(('swap-ref-r%d-arms-r%d' % (o, r), RUNS[(o, 800)],
                  [(f, RUNS[(r, f)]) for f in (560, 630, 710, 1100)], (), ()))
    return v


def report():
    rows = []
    for name, *_ in variants():
        c = json.loads((OUT / (name + '.json')).read_text(encoding='utf-8'))
        row = dict(name=name, control=[round(c['control']['fine'], 3), round(c['control']['fine_error'], 3),
                                       c['control']['tiles']],
                   choice=c['choice'], reason=c['reason'], clean=c['clean'],
                   arms={a['f_number']: a['frames'] for a in c['arms']})
        for k in c['compared']:
            row['f%d' % k['f_number']] = dict(tiles=k['tiles'], fine=round(k['fine'], 3), err=round(k['fine_error'], 3),
                                              mid=round(k['mid'], 3), focus=k['focus_shift'],
                                              width=round(k['width_ratio'], 3),
                                              rings=[round(x, 3) for x in k['by_ring']],
                                              ring_err=[round(x, 3) for x in k['by_ring_error']])
        rows.append(row)
        f5 = row.get('f560', {})
        print('%-22s ctrl %s choice f%-5d f/5.6 n %s fine %s +- %s mid %s rings %s' % (
            name, row['control'], row['choice'], f5.get('tiles'), f5.get('fine'), f5.get('err'), f5.get('mid'),
            f5.get('rings')))
    (HERE / 'results' / 'product-check.json').write_text(json.dumps(rows, indent=1, ensure_ascii=False) + '\n',
                                                         encoding='utf-8')


if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    if sys.argv[1] == 'run':
        for name, ref, arms, w, s in variants():
            run(name, ref, arms, w, s)
    else:
        report()
