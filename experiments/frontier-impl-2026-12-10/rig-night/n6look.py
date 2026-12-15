"""Lane rig-night6: a first look (unreviewed) at checker replay journals (`strehl follow`, STREHL_FOLLOW_SMEAR=on):
per run, the four-shot position check's residual (rms over groups of the witness pair shifts, px) and the smear
measure (share of members flagged, median and 10th percentile member score; score < 1 means detail lost along one
axis against the other), plus the verdict counts.

    python n6look.py NAME=journal.jsonl [...]
"""
import json
import sys

import numpy as np

print('%-16s %6s %10s %10s %9s %9s %9s  %s' % ('run', 'groups', 'shift_rms', 'shift_p90', 'flag_shr', 'score_med', 'score_p10', 'verdicts'))
for arg in sys.argv[1:]:
    name, path = arg.split('=', 1)
    rows = [json.loads(l) for l in open(path, encoding='utf-8') if l.strip()]
    rows = [r for r in rows if r.get('members') == 4]
    shifts, scores, flags, verdicts = [], [], [], {}
    for r in rows:
        for s in r.get('witness_pair_shift_px') or []:
            shifts.append(float(np.hypot(*s)))
        sm = r.get('smear') or {}
        for m in sm.get('members') or []:
            scores.append(m['score'])
            flags.append(bool(m['flagged']))
        verdicts[r.get('verdict')] = verdicts.get(r.get('verdict'), 0) + 1
    sh = np.array(shifts) if shifts else np.array([np.nan])
    sc = np.array(scores) if scores else np.array([np.nan])
    print('%-16s %6d %10.3f %10.3f %9.3f %9.3f %9.3f  %s' % (
        name, len(rows), float(np.sqrt(np.nanmean(sh ** 2))), float(np.nanpercentile(sh, 90)),
        float(np.mean(flags)) if flags else float('nan'), float(np.nanmedian(sc)), float(np.nanpercentile(sc, 10)), verdicts))
