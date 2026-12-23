"""Item 4: the hot sites a stack finds in itself against the sites the dark sets show.

    python hot.py OUT.npz NAME=FOLDER[:N] ...      N groups spread over the base groups (default: every group)

A site stands out in a group when it is over its second largest same-colour neighbour by 3 sigma of the injected model in all four shots: the
rule of `STREHL_HOT_SITES` (../qf-hotsites/scripts/rule.py, whose functions are used). For each group: x, y, least and mean excess over the
median of the eight neighbours, and that median. Heavy: run it through locked.py. compare.py reads the result.
"""
import pathlib
import sys

import numpy as np

sys.path.insert(0, 'C:/strehl-scratch/impl/wt/qf-c25/experiments/quality-fixes-2026-12-18/qf-hotsites/scripts')
sys.dont_write_bytecode = True
import hs  # noqa: E402

T = hs.TOOL
hs.ROOT = pathlib.Path('C:/strehl-scratch/impl/qf-sternocera/stage-c')
import rule  # noqa: E402

out = {}
for a in sys.argv[2:]:
    name, f = a.split('=', 1)
    f, _, n = f.rpartition(':') if f.rsplit(':', 1)[-1].isdigit() else (f, '', '')
    gs = [g for g in hs.groups(f) if g['tier'] == 'base']
    pick = sorted({round(i * (len(gs) - 1) / (int(n) - 1)) for i in range(int(n))}) if n else range(len(gs))
    rows = []
    for i in pick:
        x, y, lo, mean, md, hi, nb2 = rule.lists(hs.frames(f, gs[i]['files']), gs[i]['iso'])
        rows.append(np.c_[np.full(len(x), i), np.full(len(x), gs[i]['shutter'] or 0), x, y, lo, mean, md].astype(np.float32))
        print(name, 'group', i, 'shutter', gs[i]['shutter'], 'sites', len(x), 'mean excess over 60: %d' % (mean > 60).sum(), flush=True)
    out[name] = np.concatenate(rows)
np.savez_compressed(sys.argv[1], **out)
