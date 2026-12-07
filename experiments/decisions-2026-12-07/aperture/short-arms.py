"""The calibration's geometry on the butterfly stacks, read by `strehl aperture-check` (aperture lane, 2026-12-07).

  python short-arms.py <strehl.exe> <f/5.6 stack> <f/8 stack> <out.json> [geometries, e.g. 9x2,9x3,11x2]

A geometry NxK is N frames of the f/5.6 stack, every K-th plane (8K units apart).

The reference (f/8) is a 25-frame cluster 8 units apart (the survey's dense cluster at a sharp depth of
40); the other arm (f/5.6) 9 frames 16 apart (0.4 sharp depths), centred 11 units higher (the focus
offset table's f/8 to f/5.6), or 9 frames 8 apart. Each at several places along the stack. The
whole-stack verdict, f/8 over f/5.6, is 1.28 (this engine) and 1.29 (analyse.py), so f/5.6 over f/8
should read 0.78.
"""
import json
import pathlib
import subprocess
import sys
import tempfile

exe, a, b, out = sys.argv[1:5]
GEOMETRIES = [tuple(int(v) for v in g.split('x')) for g in (sys.argv[5].split(',') if len(sys.argv) > 5 else ['9x2', '9x1', '7x2'])]
A0, B0 = 22275, 22265  # first focus of each stack, 8 units apart thereafter
res = {}
for c in (18, 30, 42, 54, 66, 78):
    centre = B0 + 8 * c
    ref = (centre - 96 - 2, centre + 96 + 2)
    for n, every in GEOMETRIES:
        half = (n // 2) * 8 * every
        k = round((centre + 11 - A0) / 8)  # the f/5.6 plane nearest the offset centre
        mid = A0 + 8 * k
        arm = (mid - half - 2, mid + half + 2)
        with tempfile.TemporaryDirectory() as tmp:
            j = pathlib.Path(tmp) / 'c.json'
            cmd = [exe, 'aperture-check', '--arm', f'560={a}', '--arm', f'800={b}', '--reference', '800',
                   '--shift', '800=6,10', '--window', f'800={ref[0]}..{ref[1]}', '--window', f'560={arm[0]}..{arm[1]}',
                   '--stride', f'560={every}', '--json', str(j)]
            p = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8')
            if p.returncode != 0:
                res[f'{c} {n}x{8 * every}'] = {'error': p.stderr.strip()[-300:]}
                print(c, n, every, 'error', p.stderr.strip()[-200:], flush=True)
                continue
            d = json.loads(j.read_text(encoding='utf-8'))
        x = d['compared'][0]
        key = f'plane {c}, f/5.6 {n} frames {8 * every} apart'
        res[key] = {'clean': d['clean'], 'tiles': x['tiles'], 'fine': x['fine'], 'fine_error': x['fine_error'],
                    'mid': x['mid'], 'focus_shift': x['focus_shift'], 'focus_shift_error': x['focus_shift_error'],
                    'width_ratio': x['width_ratio'], 'control': d['control'], 'choice': d['choice'],
                    'verdict': d['verdict'], 'reason': d['reason'], 'seconds': d['seconds'],
                    'frames': [r['frames'] for r in d['arms']]}
        print(key, d['clean'], x['tiles'], 'fine %.3f +- %.3f' % (x['fine'], x['fine_error']), 'dz %.1f' % x['focus_shift'],
              'ctl %.3f' % d['control']['fine'], d['choice'], d['reason'], '%.1f s' % d['seconds'], flush=True)
json.dump(res, open(out, 'w'), indent=1)
