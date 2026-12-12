"""Review of lane frame-blur: the lane's capture-side rules played on the beetle's four stacks, all rules together.

  python rb_retake.py

The rules (lane record, section 3): a group whose worst member scores under 0.85 is retaken, at most twice; the plane
keeps the attempt whose worst member is best; once 3 of the last 5 groups were smeared (first attempt under 0.85),
retakes for smear stop for the rest of the stack. The existing cap (2 retakes a stack) is not applied (the lane's
"2 a group" column). A retake's worst-member score is drawn from the same stack's first attempts (the lane's own
assumption: smears are not clustered). 4 000 draws, seed 5. Time per attempt: member 4 ready minus the intent (6.84 s
at 1 s, 15.5 s at 3.2 s; lane record section 2 of round 2) plus no settle.
Also the same with the retake limit at the flag threshold (0.94 and rule 2's anisotropy are approximated by the
worst member's s alone).
"""
import gzip
import json
import pathlib

import numpy as np

HERE = pathlib.Path(__file__).resolve()
MEM = HERE.parents[2] / 'frame-blur' / 'results' / 'members-a.jsonl.gz'
rows = [json.loads(l) for l in gzip.open(MEM, 'rt')]
SEC = {'n1': 6.84, 'n2': 15.5, 'n3': 6.84, 'n4': 15.5}
rng = np.random.default_rng(5)
for lim in (0.85, 0.94):
    print('retake limit %.2f' % lim)
    for t in ('n1', 'n2', 'n3', 'n4'):
        g = {}
        for r in rows:
            if r['tag'] == t and r.get('tier', 'base') == 'base':
                g.setdefault(r['ordinal'], {}).setdefault(r['group'], []).append(r['s'])
        first = []
        for o in sorted(g):
            gs = [v for v in g[o].values() if len(v) == 4]
            first.append(min(gs[0]))          # the plane's first complete attempt
        first = np.array(first)
        res = []
        for _ in range(4000):
            hist, stopped, rt, kept = [], False, 0, []
            for w in first:
                best = w
                sm = w < lim
                if sm and not stopped:
                    for _k in range(2):
                        rt += 1
                        x = rng.choice(first)
                        best = max(best, x)
                        if best >= lim:
                            break
                hist.append(sm)
                if sum(hist[-5:]) >= 3:
                    stopped = True
                kept.append(best)
            kept = np.array(kept)
            res.append((rt, (kept < lim).sum(), (kept < 0.85).sum(), kept.mean(), stopped))
        res = np.array(res, float)
        print('  %s: groups %d, first attempts under the limit %d | retakes %.1f (%.0f RAWs, %.0f s added) | left under '
              'the limit %.1f, under 0.85 %.1f | mean worst %.3f -> %.3f | stop rule fired in %.0f %% of draws' % (
                  t, len(first), (first < lim).sum(), res[:, 0].mean(), 4 * res[:, 0].mean(),
                  SEC[t] * res[:, 0].mean(), res[:, 1].mean(), res[:, 2].mean(), first.mean(), res[:, 3].mean(),
                  100 * res[:, 4].mean()))
