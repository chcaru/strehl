"""folds.py ARM [...]: folds the kept window again, one arm after another under the PC's lock, and keeps each merge as arr/fold-ARM.npy.
A copy of the window lies in a store of this lane's own. It was filled by another build, so `filled_by` names that one."""
import os, sys, numpy as np
sys.path.insert(0, 'scripts')
import bench
from bench import render, fold
O = 'G:/strehl-work/qf-scarabfaults/arr/'
HAZE = {'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative-contrast'}
FINE = HAZE | {'STREHL_PYRAMID_COARSE_EVIDENCE_FINEST': '1'}
ARMS = dict(unset=({}, {}), haze=(HAZE, {}), fine=(FINE, {}), haze_noclamp=(HAZE, dict(without='clamp')), haze_nogate=(HAZE, dict(without='gate')),
            haze_nolift=(HAZE, dict(without='lift')), haze_nopool=(HAZE, dict(without='pooled', on='processor')), haze_nonoise=(HAZE, dict(without='noise')),
            haze_perlevel=(HAZE | {'STREHL_HULL': 'per-level'}, {}), haze_noens=(HAZE | {'STREHL_PYRAMID_ENSEMBLE': 'off'}, {}),
            fine_noclamp=(FINE, dict(without='clamp')), unset_noclamp=({}, dict(without='clamp')), haze_win=(HAZE, dict(on='processor')),
            haze_pool8=(HAZE | {'STREHL_PYRAMID_POOLED_RATIO': '8'}, {}), haze_pool1=(HAZE | {'STREHL_PYRAMID_POOLED_RATIO': '1'}, {}),
            haze_low=(HAZE | {'STREHL_PYRAMID_COARSE_EVIDENCE_CONTRAST': '0.0,0.02'}, {}), fine_low=(FINE | {'STREHL_PYRAMID_COARSE_EVIDENCE_CONTRAST': '0.0,0.02'}, {}),
            haze_depth=(HAZE | {'STREHL_FUSION': 'depth'}, {}), depth=({'STREHL_FUSION': 'depth'}, {}), surface=({'STREHL_FUSION': 'surface'}, {}),
            calibrated=({'STREHL_FUSION': 'calibrated'}, {}), prior=({'STREHL_FUSION': 'prior'}, {}))
if __name__ == '__main__':
    w = bench.Window('G:/strehl-work/qf-scarabfaults/store/scarab')
    if not hasattr(w, 'program') or not w.program: w.program = os.environ['BENCH_PROGRAM']
    w = w.wide
    for name in sys.argv[1:]:
        recipe, how = ARMS[name]
        try:
            with render.held('scarabfaults fold ' + name, need=14): a = fold(w, recipe, filled_by=w.build, **how)
        except (RuntimeError, ValueError) as e: print(name, 'REFUSED', str(e)[:600]); continue
        np.save(O + 'fold-%s.npy' % name, a.light.astype(np.float32))
        if name == 'haze_win':
            for s in range(len(a.winner)): np.save(O + 'win-%d.npy' % s, a.winner[s].astype(np.int16)); np.save(O + 'sure-%d.npy' % s, a.sure[s].astype(np.float32))
        d = np.abs(a.light - w.whole); print(name, a.light.shape, 'from the whole render, median %.2f, 99 %% %.1f DN' % (np.median(d), np.percentile(d, 99)), flush=True)
