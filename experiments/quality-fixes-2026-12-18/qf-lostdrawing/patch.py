"""Question 6, the proposal, A TRY ON THE KEPT PLANES, no engine result. Where the merge stands at the least of all planes over a whole
neighbourhood, its sizes contradict each other and say nothing. There, and only there, one weight a plane is used for all sizes together: how
strong its finest detail is (1 to 2 px, in light bent so that the noise is 1 everywhere, pooled over 6 px), to the power 8, against the
strongest plane at that px. Where no plane shows that detail over 4 times its noise, the merge stays as it is.
    python -B patch.py <subject> <arm> ...     writes 'patched <arm>';  'placebo' as the first arm: the same weights 24 planes off, on the next arm"""
import places as P
from common import *
from folds import folder, slug

name, *arms = sys.argv[1:]
f, w = folder(name), opened(name).wide
OFF, n = 256, len(w.frames)
inner = np.s_[OFF:-OFF, OFF:-OFF]
load = lambda s: np.load(f / (slug(s) + '.npy'))


def strength(k):
    g = np.ascontiguousarray(np.asarray(w.planes[k])[..., 1])
    return np.sqrt(np.maximum(P.gb(P.narrow(g) ** 2, 6.) / P.LEFT ** 2 - 1, 0))[inner]


off = 24 if arms[0] == 'placebo' else 0
arms = arms[1:] if off else arms
top = None
for k in range(n):
    s = strength(k)
    top = s if top is None else np.maximum(top, s, out=top)
num, den = np.zeros((*top.shape, 3), 'f4'), np.zeros(top.shape, 'f4')
for k in range(n):
    q = (strength(k) / np.maximum(top, 1e-6)) ** 8
    v = np.asarray(w.planes[(k + off) % n])[inner]
    num += q[..., None] * v
    den += q
one = num / np.maximum(den, 1e-12)[..., None]
low = load('low')
for a in arms:
    m = load(a)
    at = P.gb((m[..., 1] <= low[..., 1]).astype('f4'), 6.)
    share = np.clip((at - .5) / .3, 0, 1) * np.clip((top - 2) / 2, 0, 1)
    out = m + share[..., None] * (one - m)
    np.save(f / (slug(('placebo ' if off else 'patched ') + a) + '.npy'), out)
    print(name, a, 'changes %.1f %% of the px by over half' % (100 * (share > .5).mean()), flush=True)
