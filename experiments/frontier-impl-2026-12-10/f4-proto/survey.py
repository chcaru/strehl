"""Lane f4-proto, step 1: where does today's master draw a near hair broken or see-through?

  python survey.py <tag> <name> [<name> ...]

Per crop stack (crops.py): the two-layer analysis, which layer the master follows, the front area's skeleton
split into segments, and the continuity counter (f4lib.count_breaks). Prints one line per crop and writes
C:/strehl-scratch/impl/f4-proto/survey/<tag>-<name>.json with the per-segment records and an npz of the maps.
"""
import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import f4lib as L  # noqa: E402

tag = sys.argv[1]
od = L.ROOT / 'survey'
od.mkdir(parents=True, exist_ok=True)
for name in sys.argv[2:]:
    d = L.load(tag, name)
    tl = L.two_layer(d['lum'])
    cf, cb, slope = L.follow(d['mlum'], d['lum'], tl)
    lit = d['mlum'] > np.percentile(d['mlum'], 5) * 0 + 0.02 * np.percentile(d['mlum'], 99)
    two = tl['two'] & lit
    F = cf >= 0.6
    Bk = (~F) & (cb > cf + 0.1)
    fm = L.front_mask(tl) & lit
    lab, keep = L.segments(fm)
    cnt = L.count_breaks(lab, keep, cf, cb)
    gap = (tl['front'] - tl['back'])[two]
    line = ('%s %s colour-resid %.3f | two-layered %.1f %% of lit | of those master follows front %.0f %% back %.0f %% '
            '| segments %d broken %d missing %d | skeleton px F %.0f %% B %.0f %% | median gap %.0f planes' % (
                tag, name, d['colour_resid'], 100 * two.sum() / lit.sum(), 100 * (F & two).sum() / max(two.sum(), 1),
                100 * (Bk & two).sum() / max(two.sum(), 1), cnt['segments'], cnt['broken'], cnt['missing'],
                100 * cnt['px_F'] / max(cnt['px'], 1), 100 * cnt['px_B'] / max(cnt['px'], 1),
                np.median(gap) if gap.size else -1))
    print(line, flush=True)
    rec = {k: v for k, v in cnt.items()}
    rec['line'] = line
    (od / ('%s-%s.json' % (tag, name))).write_text(json.dumps(rec, indent=1) + '\n')
    np.savez(od / ('%s-%s-maps.npz' % (tag, name)), two=two, front=tl['front'], back=tl['back'], cf=cf, cb=cb,
             slope=slope, fm=fm, lab=lab, keep=np.array(keep), planes=d['planes'])
