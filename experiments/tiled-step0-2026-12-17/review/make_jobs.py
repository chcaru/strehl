"""Write the review's job files (inputs read only: the lane's masters and depth maps).

    python -I make_jobs.py
"""
import json
import pathlib

R = 'C:/strehl-scratch/impl/step0-analysis/render/'
N7 = 'C:/strehl-scratch/impl/rig-night7/render/out/'
LANE = 'C:/strehl-scratch/impl/wt/review-step0/experiments/tiled-step0-2026-12-17/results/'
here = pathlib.Path(__file__).parent / 'jobs'
here.mkdir(exist_ok=True)


def side(a, b, full, depth_dir):
    d = dict(a=R + a + '/master.tiff', b=R + b + '/master.tiff', full=full)
    if depth_dir:
        d.update(depth=depth_dir + '/result.depth.tif', depth_json=depth_dir + '/result.depth.json')
    return d


T = side('T-odd', 'T-even', R + 'T-full/master.tiff', R + 'T-full')
F1 = side('F1-odd', 'F1-even', R + 'F1-full/master.tiff', R + 'F1-full')
F2 = side('F2-odd', 'F2-even', N7 + 'F2/master.tiff', N7 + 'F2')
X = side('X-odd', 'X-even', R + 'X-odd-r/master.tiff', R + 'X-odd-r')
Y = side('Y-odd', 'Y-even', R + 'Y-odd-r/master.tiff', R + 'Y-odd-r')
W = side('W-odd', 'W-even', R + 'W-base/master.tiff', R + 'W-base')
S = side('S-odd', 'S-even', R + 'S-base/master.tiff', None)
TH = [3.0, 10.0, 30.0]
jobs = {
    'main-F1-lanepairs': dict(close=T, wide=F1, m0=2.83, pairs_from=LANE + 'detail-main.json', thresholds=TH,
                              per_pair='model'),
    'main-F2-lanepairs': dict(close=T, wide=F2, m0=2.83, pairs_from=LANE + 'detail-main-F2.json', thresholds=TH),
    'main-F1-ownpairs': dict(close=T, wide=F1, m0=2.83, thresholds=[10.0], corrections=['model', 'free'],
                             per_pair='model'),
    'main-F2-ownpairs': dict(close=T, wide=F2, m0=2.83, thresholds=[10.0], corrections=['model', 'free']),
    'fail-F1-enlarged': dict(close=T, wide=F1, m0=2.83, pairs_from=LANE + 'detail-main.json', thresholds=[10.0],
                             plant='wide-enlarged', corrections=['none', 'model', 'free']),
    'fail-reduce': dict(close=T, wide=F1, m0=2.83, pairs_from=LANE + 'detail-main.json', thresholds=[10.0],
                        plant='reduce', corrections=['none', 'model', 'free']),
    'null-F1-F2': dict(close=F1, wide=F2, m0=1.0, tile=181, thresholds=[10.0], corrections=['none', 'model', 'free']),
    'positive-X-Y': dict(close=X, wide=Y, m0=2.83, thresholds=[10.0], corrections=['model', 'free']),
    'single-W-S': dict(close=W, wide=S, m0=1.0, thresholds=[10.0], corrections=['model', 'free']),
}
# The close -> 1x mapping is not one similarity (reg_diag.py: m 2.85 to 2.90 by region, residuals 3 to 7 px); this
# review's global AKAZE fit (2.910) is pulled by regions away from the pairs. The tile readings therefore use the
# lane's fitted similarity (m 2.849; the matches near the pairs give 2.856), so that the estimator is what differs.
lane_M = {name: json.loads(pathlib.Path(LANE + name + '.json').read_text())['M_close_to_wide']
          for name in ('detail-main', 'detail-main-F2', 'detail-positive')}
for k in ('main-F1-lanepairs', 'main-F1-ownpairs', 'fail-F1-enlarged', 'fail-reduce'):
    jobs[k]['M_close_to_wide'] = lane_M['detail-main']
for k in ('main-F2-lanepairs', 'main-F2-ownpairs'):
    jobs[k]['M_close_to_wide'] = lane_M['detail-main-F2']
jobs['positive-X-Y']['M_close_to_wide'] = lane_M['detail-positive']
jobs['main-F1-ownreg'] = dict(jobs['main-F1-lanepairs'], thresholds=[10.0], corrections=['model'])
jobs['main-F1-ownreg'].pop('M_close_to_wide')
jobs['main-F1-ownreg'].pop('per_pair')
for k, v in jobs.items():
    (here / (k + '.json')).write_text(json.dumps(v, indent=1) + '\n')
print('written', sorted(jobs))
