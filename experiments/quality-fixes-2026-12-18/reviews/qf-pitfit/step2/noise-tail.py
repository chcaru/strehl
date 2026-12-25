"""Where the form is far noisier than today, and what the restoration's gate would see there."""
import numpy as np; z = np.load('G:/strehl-work/qf-review-pitfit/out-noise.npz'); c = (slice(150, -150),) * 2; a, b, fa, fb, M, t, f = [z[k][c] for k in ('a', 'b', 'fa', 'fb', 'M', 't', 'f')]
R = fb / np.maximum(fa, 1e-3); one = np.sqrt(1.8 + .4 * np.maximum(t, 0)); on = M > .5; rel = lambda x, k: np.round(np.quantile((x / np.maximum(t, 30))[k], (.5, .9)) * 100, 2)
for lo, hi in ((0, .9), (.9, 1.1), (1.1, 1.5), (1.5, 2), (2, 99)):
    k = on & (R > lo) & (R <= hi); print('form over today %4.1f to %4.1f: %.4f of the masked sites (%.4f of all); light there 10, 50, 90 %%: %s DN; noise in %% of the light, median and 90 %%: today %s, form %s; form over one plane\'s noise, median %.2f; over 1 on %.2f' % (lo, hi, k.sum() / on.sum(), k.mean(), np.round(np.quantile(t[k], (.1, .5, .9))), rel(a, k), rel(b, k), np.median((fb / one)[k]), ((fb / one)[k] > 1).mean()))
print('today over one plane\'s noise, over 1 on %.3f of all masked sites, the form on %.3f' % (((fa / one)[on] > 1).mean(), ((fb / one)[on] > 1).mean()))
