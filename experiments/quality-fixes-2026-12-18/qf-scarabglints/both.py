"""The arms of round 2, by main's program with STREHL_SITE_LIFT_DETAIL: python -B both.py scarab-3 scarab-2 scarab-1
cure: the switches of the cure's whole master. on: one exposure in place of the pit cure. both: that, and the sites' differences kept whole.
Kept: merge-<window>-<arm>.npy, the merge in DN; <arm>2-<window>.npy, finished, 1.0 = clipped."""
from base import *
from bench import render

ARMS = {'cure': {'STREHL_PYRAMID_PITS': 'two-reads'}, 'on': {'STREHL_PYRAMID_ONE_EXPOSURE': 'on'},
        'both': {'STREHL_PYRAMID_ONE_EXPOSURE': 'on', 'STREHL_SITE_LIFT_DETAIL': 'whole'}}
if __name__ == '__main__':
    for name in sys.argv[1:]:
        w = arms.place(name, 256); x0, y0 = w.where(0, 0); h, wd = w.shape; c = np.s_[256:-256, 256:-256]; print('##', name, flush=True)
        for arm, s in ARMS.items():
            with render.held('scarabglints ' + name, need=14):
                a = bench.fold(w, arms.HAZE | s, filled_by=w.build, camera=None if w.about.get('noise') else arms.CAMERA)
            np.save(G / 'out' / f'merge-{name}-{arm}.npy', np.asarray(a.light, np.float32))
            f = arms.finished(name, w, a, arms.LAYER | {'STREHL_GLINT_LAYER_CONSERVE': '3'}); np.save(G / 'out' / f'{arm}2-{name}.npy', f)
            if arm == 'cure':
                d = np.abs(f - strip(MASTER['cure'], y0, x0, h, wd))[c]; t = np.abs(f - strip(MASTER['today'], y0, x0, h, wd))[c]
                print(f'cure against its whole master: middle {np.median(d):.6f}, 99 % {np.quantile(d[::3, ::3], .99):.6f}, most {d.max():.4f}; control, today\'s master: 99 % {np.quantile(t[::3, ::3], .99):.6f}', flush=True)
            if arm == 'on':
                d = np.abs(f - np.load(G / 'out' / f'on-{name}.npy')); print(f'`on` by the new program against the old one: values that differ {np.mean(d > 0):.4%}, most {d.max():.5f}', flush=True)
        del f, a
