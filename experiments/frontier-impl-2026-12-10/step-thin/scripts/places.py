"""Lane step-thin: crop places by rule, on the whole stack's grid, before any crop is looked at.

  python -I places.py <prefix> <ref tag> <arm tag (as installed)> <arm selection json>

Rules (tile centres, 256 px tiles of results/<prefix>/select.json):
- worst: the textured tile with the lowest green B2 transfer of the arm against the whole stack (as installed);
- gap: among textured tiles in the top quarter of fine signal (cn_B3), the one whose focus lies farthest from the
  arm's nearest plane (the whole stack's depth map; the arm's planes from its selection);
- fine: the textured tile with the most fine signal (cn_B3), ROI 1 (the second window);
- shadow: the subject tile at the 3rd percentile of the whole stack's green level;
- quiet: the subject tile with the least fine signal (lowest cn_B3), either ROI: where noise shows first;
- glint: the brightest green site of the whole stack (as installed) in ROI 0, away from the edges.
Writes results/<prefix>/places-<arm>.json and prints the place specs for crops.py.
"""
import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import measure as MS

SCR = pathlib.Path('C:/strehl-scratch/impl/step-thin')
prefix, ref, arm, selp = sys.argv[1:5]
sel = json.loads((SCR / 'results' / prefix / 'select.json').read_text())
pair = json.loads((SCR / 'results' / prefix / ('pair-%s-%s.json' % (ref, arm))).read_text())
arm_t = np.array(json.loads(pathlib.Path(selp).read_text())['targets'], float)
out = {}
for roi in ('0', '1'):
    tl = {(t['y'], t['x']): t for t in sel['rois'][roi]['tiles']}
    pr = {(t['y'], t['x']): t for t in pair['rois'][roi]['tiles']}
    tex = [k for k, t in tl.items() if t['textured'] and k in pr and MS.in_window(prefix, (arm,), t)]
    if roi == '0':
        k = min(tex, key=lambda k: pr[k]['TB2'])
        out['worst'] = dict(roi=0, y=k[0] + 128, x=k[1] + 128, TB2=pr[k]['TB2'])
    elif tex:
        k1 = min(tex, key=lambda k: pr[k]['TB2'])
        out['worst1'] = dict(roi=1, y=k1[0] + 128, x=k1[1] + 128, TB2=pr[k1]['TB2'])
    c3 = np.array([tl[k]['cn']['B3'] for k in tex])
    q = np.percentile(c3, 75) if len(c3) else np.inf
    best = None
    for k in tex:
        t = tl[k]
        if t['cn']['B3'] < q or t.get('focus') is None:
            continue
        f = t['focus']
        d = float(np.min(np.abs(arm_t - f)))
        if best is None or d > best[0]:
            best = (d, k, f)
    if best:
        out['gap%s' % ('' if roi == '0' else '1')] = dict(roi=int(roi), y=best[1][0] + 128, x=best[1][1] + 128,
                                                         distance_units=best[0], focus=best[2])
    if roi == '1' and tex:
        k = max(tex, key=lambda k: tl[k]['cn']['B3'])
        out['fine'] = dict(roi=1, y=k[0] + 128, x=k[1] + 128, cnB3=tl[k]['cn']['B3'])
    qs = [k for k, t in tl.items() if t['subject'] and MS.in_window(prefix, (arm,), t) and k in pr]
    if qs:
        k = min(qs, key=lambda k: tl[k]['cn']['B3'])
        if 'quiet' not in out or tl[k]['cn']['B3'] < out['quiet']['cnB3']:
            out['quiet'] = dict(roi=int(roi), y=k[0] + 128, x=k[1] + 128, cnB3=tl[k]['cn']['B3'],
                                level=tl[k]['level'][1])
    if roi == '0':
        sub = sorted([k for k, t in tl.items() if t['subject'] and MS.in_window(prefix, (arm,), t)],
                     key=lambda k: tl[k]['level'][1])
        k = sub[int(0.03 * len(sub))]
        out['shadow'] = dict(roi=0, y=k[0] + 128, x=k[1] + 128, level=tl[k]['level'][1])
R = np.load(SCR / 'out' / ref / 'roi0.npy')[..., 1].astype(np.float32)
R[:256], R[-256:], R[:, :256], R[:, -256:] = 0, 0, 0, 0
iy, ix = np.unravel_index(int(np.argmax(R)), R.shape)
out['glint'] = dict(roi=0, y=int(iy), x=int(ix), level=float(R[iy, ix]))
(SCR / 'results' / prefix / ('places-%s.json' % arm)).write_text(json.dumps(out, indent=1) + '\n')
print(json.dumps(out))
print(' '.join('%s:%d:%d:%d' % (n, p['roi'], p['y'], p['x']) for n, p in out.items()))
