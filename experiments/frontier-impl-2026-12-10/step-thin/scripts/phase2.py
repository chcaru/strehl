"""Lane step-thin: the second-phase config of a stack (the windowed arms), after its ROIs are chosen.

  python -I phase2.py <prefix> <capture> <rois> <lo plane> <hi plane> <out cfg>

Arms, all over planes lo..hi (1-based) and without highlight groups: Ww (every plane), K2w, K3aw (phase 0), K3bw
(phase 1, the null), K4w, K6w. Kinds: r, nr; s (the window's own restoration strength: target sigma and, when fitted, cutoffs) for K2w, K3aw and K4w.
"""
import json
import sys

prefix, cap, rois, lo, hi, out = sys.argv[1:7]
lo, hi = int(lo), int(hi)
nr = ['STREHL_OPTICAL_RESTORE=off']
arms = [dict(name='Ww', sel=[lo, hi, 1, 0, 'none'], kinds=dict(r=[], nr=nr))]
for name, k, ph, c in (('K2w', 2, 0, True), ('K3aw', 3, 0, True), ('K3bw', 3, 1, False), ('K4w', 4, 0, True),
                       ('K6w', 6, 0, False)):
    kinds = dict(r=[], nr=nr)
    if c:
        kinds['s'] = 'whole'
    arms.append(dict(name=name, sel=[lo, hi, k, ph, 'none'], kinds=kinds))
cfg = dict(prefix=prefix, capture=cap, rois=rois, cutoff_from=prefix + 'Ww-r', arms=arms)
open(out, 'w').write(json.dumps(cfg, indent=1) + '\n')
print(out)
