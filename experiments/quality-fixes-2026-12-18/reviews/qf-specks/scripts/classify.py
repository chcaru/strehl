"""qf-review-specks: what independent witnesses say about a list of sites, by the rule fixed before the sites were seen
(tables/expected-before-counting.txt).

    python -I classify.py <patches npz> <out txt> [<patches npz of another pass> ...]

patches npz: from patches.py (or its other-pass form, where every plane kept is an independent witness).
Reading of a window: the largest same-colour sample within 2 sites of its centre, less the median of the same-colour
samples at least 5 sites out; divided by the site's rise (its value less the same median in its own window).
  own     the other three shots of the group (the rule's own witness: printed, not used)
  A       the short group on the same plane, same shot, same site only (centre sample), times the shutters' ratio
  B       planes one step before and after, each plane's largest of four shots
  B2      two steps (printed, not used)
  C       other passes
A witness counts as seeing light when it reads 0.35 or more of the rise and 4 sigma of its own noise."""
import sys

import numpy as np

sys.path.insert(0, __file__.replace('\\', '/').rsplit('/', 1)[0])
import cap

yy, xx = np.mgrid[-8:9, -8:9]
SAME = {0: (yy % 2 == 0) & (xx % 2 == 0), 1: (yy + xx) % 2 == 0, 2: (yy % 2 == 0) & (xx % 2 == 0)}
NEAR, FAR = np.maximum(abs(yy), abs(xx)) <= 2, np.maximum(abs(yy), abs(xx)) >= 5


def light(P, c):
    """Windows (..., 17, 17) of colour c centred on that colour -> largest within 2 over the surround, and the surround."""
    n, f = P[..., SAME[c] & NEAR], P[..., SAME[c] & FAR]
    miss = P[..., 8, 8] == -32768
    far = np.median(f, -1).astype(np.float32)
    v = n.max(-1).astype(np.float32) - far
    v[miss] = np.nan
    return v, far


def read(z):
    S, B, C, t, ts = z['sites'], z['base'], z['short'], float(z['t']), z['ts']
    R = B.shape[1] // 2
    out = []
    for i, s in enumerate(S):
        c, m = int(cap.colour(s[2], s[3])), int(s[1])
        own = B[i, R, m]
        far = np.median(own[SAME[c] & FAR])
        rise = float(own[8, 8] - far)
        if len(s) > 5:
            rise = max(rise, float(s[5]))        # a place read aside has no rise of its own: the site's it stands for
        v, _ = light(B[i], c)
        others = np.nanmax(np.r_[[v[R, k] for k in range(4) if k != m], -np.inf]) / rise
        with np.errstate(all='ignore'):
            pl = np.nanmax(np.where(np.isnan(v), -np.inf, v), 1) / rise
        pl[np.isinf(pl)] = np.nan
        a = np.nan
        if C[i, R, m, 8, 8] != -32768:
            w = C[i, R, m]
            f = t / ts[i, R]
            a = (float(w[8, 8]) - np.median(w[SAME[c] & FAR])) * f / rise
            na = 4 * float(cap.sigma(np.median(w[SAME[c] & FAR]))) * f / rise
        else:
            na = 0
        out.append((rise, far, others, a, na, pl[R - 1] if R else np.nan, pl[R + 1] if R else np.nan,
                    pl[R - 2] if R > 1 else np.nan, pl[R + 2] if R > 1 else np.nan))
    return np.array(out, float)


def verdict(W, extra=None):
    """W from read(); extra: per site the largest reading of the other passes (nan without)."""
    v = []
    for i, w in enumerate(W):
        t = [(w[3], max(.35, w[4])), (w[5], .35), (w[6], .35)]
        if extra is not None:
            t += [(e, .35) for e in np.atleast_1d(extra[i])]
        t = [(a, b) for a, b in t if np.isfinite(a)]
        if any(a >= b for a, b in t):
            v.append('real')
        elif t and all(a < .20 or (k == 0 and a < b and np.isfinite(w[3])) for k, (a, b) in enumerate(t)):
            v.append('strike')
        else:
            v.append('open')
    return np.array(v)


def upper(k, n, a=.05):
    """Clopper-Pearson 95 % interval of a share."""
    from scipy.stats import beta
    return (beta.ppf(a / 2, k, n - k + 1) if k else 0.0), (beta.ppf(1 - a / 2, k + 1, n - k) if k < n else 1.0)


if __name__ == '__main__':
    z = np.load(sys.argv[1])
    W = read(z)
    v = verdict(W)
    L = ['%s: %d sites' % (sys.argv[1], len(v)), str({k: int((v == k).sum()) for k in ('strike', 'real', 'open')}),
         ' plane shot     x     y | rise surround | own  A(0.6 s) (its 4 sigma) before after | two before, after | verdict']
    for s, w, q in zip(z['sites'], W, v):
        L.append(' %5d %4d %5d %5d | %5.0f %5.0f | %5.2f %5.2f (%4.2f) %5.2f %5.2f | %5.2f %5.2f | %s' % (*s[:4], *w, q))
    open(sys.argv[2], 'w', newline='\n').write('\n'.join(L) + '\n')
    print('\n'.join(L[:3]))
