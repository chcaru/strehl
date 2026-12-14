"""Lane f4-proto, step 3 on the real crops: the rule (proto.py) against today's master, with the counter.

  python step3.py <tag> <name> [<name> ...]

Per crop: today's breaks (step1's counter), the breaks left after the rule (the counter re-run on the
composite with today's s_ref), the same for the placebo (front plane read 8 planes too far back, `wrong=-8`),
and what the change does to the picture: through the crop's fitted photograph curve (f4lib.lut_fit), the
largest and the 99th-percentile change of the displayed luma in 8-bit steps inside the feather, and per
today's break the largest change within 4 px of it (the visibility proxy used to choose crops). Also the
change outside the feather (must be 0). Writes step3/<tag>-<name>.json and -C.npz (composites).
"""
import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import f4lib as L  # noqa: E402
import hairs as Hh  # noqa: E402
import proto as Pr  # noqa: E402
import step1 as S1  # noqa: E402

tag = sys.argv[1]
od = L.ROOT / 'step3'
od.mkdir(parents=True, exist_ok=True)
for name in sys.argv[2:]:
    d = L.load(tag, name)
    a = Hh.analyse(d)
    sk = Hh.skeleton(a['hair'])
    today = Hh.breaks(a, sk)
    f, resid = L.lut_fit(d['master'], d['result'].astype(np.float64))
    yl = np.array([0.2126, 0.7152, 0.0722])
    disp0 = f(d['master']) @ yl / 257
    out = {'lut_resid_8bit': resid, 'today': {k: v for k, v in today.items() if k != 'lost'}}
    comps = {}
    for arm, wrong in (('rule', 0), ('placebo-8', -8)):
        r = Pr.rule(d, a, sk, wrong=wrong)
        c2 = S1.recount(a, sk, r['C'], today['s_ref'])
        disp = f(r['C']) @ yl / 257
        dd = np.abs(disp - disp0)
        inside = r['W'] > 0
        per = []
        yy, xx = np.mgrid[:dd.shape[0], :dd.shape[1]]
        for b in today['records']:
            m = np.hypot(yy - b['cy'], xx - b['cx']) <= 4 + b['px'] / 2
            per.append(float(dd[m].max()))
        out[arm] = {'breaks': c2['breaks'], 'lost_px': c2['lost_px'], 'crossing_px': c2['crossing_px'],
                    'change_max_8bit': float(dd[inside].max()) if inside.any() else 0.0,
                    'change_p99_8bit': float(np.percentile(dd[inside], 99)) if inside.any() else 0.0,
                    'change_outside_max': float(np.abs(r['C'] - d['master'])[~inside].max()),
                    'feather_px': int(inside.sum()), 'per_break_change_max_8bit': per}
        comps[arm] = r['C']
        comps[arm + '-M'] = r['M']
        comps[arm + '-W'] = r['W']
    line = ('%s %s | lut resid %.2f | today breaks %d (lost px %d of %d crossing) | rule breaks %d lost px %d | '
            'placebo breaks %d lost px %d | change in feather max %.1f p99 %.1f 8-bit steps, outside %.1g | '
            'per-break change median %.1f max %.1f' % (
                tag, name, resid, today['breaks'], today['lost_px'], today['crossing_px'], out['rule']['breaks'],
                out['rule']['lost_px'], out['placebo-8']['breaks'], out['placebo-8']['lost_px'],
                out['rule']['change_max_8bit'], out['rule']['change_p99_8bit'], out['rule']['change_outside_max'],
                np.median(out['rule']['per_break_change_max_8bit']) if today['records'] else 0,
                max(out['rule']['per_break_change_max_8bit']) if today['records'] else 0))
    print(line, flush=True)
    out['line'] = line
    (od / ('%s-%s.json' % (tag, name))).write_text(json.dumps(out, indent=1) + '\n')
    np.savez(od / ('%s-%s-C.npz' % (tag, name)), **comps)
