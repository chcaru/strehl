"""Review of qf-closeupp0: lone bright sites in single frames of the survey, counted over whole raw frames.

    python -I specks.py <work dir of extract.py> <out txt>

A speck here: one site at least T DN over the median of the 25 nearest sites of its colour, every one of the 8 touching
sites under a tenth of that (light through this lens at f/8 cannot do that: its smallest spot covers several sites; one
colour's filter alone cannot either, the touching sites include both other colours but a saturated blue or red glint is
the case to watch, so the count is also given where the frame is dark: local median under 30 DN), and the same sensor
site quiet in every other frame (at most 2 of 141 over 40 DN), so not a fixed bright site.
Control: the same test on sites that ARE lit, one in ten of the brightest hits, must keep almost none (glints have skirts).
"""
import sys
import numpy as np
d, out = sys.argv[1:3]
H = [np.load('%s/hits-%03d.npy' % (d, k)) for k in range(141)]
site = np.concatenate([h[:, 0].astype(np.int64) * 9504 + h[:, 1].astype(np.int64) for h in H])
fr = np.concatenate([np.full(len(h), k) for k, h in enumerate(H)])
A = np.concatenate(H)
u, inv, cnt = np.unique(site, return_inverse=True, return_counts=True)
rep = cnt[inv]
L = []
def say(s):
    L.append(s); print(s)
say('hits over 40 DN: %d in 141 frames; sites that repeat in 70 or more frames: %d, in 12 or more %d' % (len(A), (cnt >= 70).sum(), (cnt >= 12).sum()))
lone = A[:, 3] < 0.1 * A[:, 2]
for T in (60, 100, 200, 400, 1000):
    q = (A[:, 2] >= T) & (rep <= 2)
    s = q & lone; dk = s & (A[:, 4] < 30)
    k = np.bincount(fr[s], minlength=141); kd = np.bincount(fr[dk], minlength=141)
    say('over %4d DN: %5d bright once, %4d of them alone (no skirt); %4d of those in dark surroundings; a frame: %.2f (dark %.2f), most in one frame %d; share kept of all bright sites %.4f' % (T, q.sum(), s.sum(), dk.sum(), s.sum() / 141, kd.sum() / 141, k.max(), s.sum() / max(q.sum(), 1)))
# clusters: neighbours within 3 sites in the same frame
s = np.nonzero((A[:, 2] >= 60) & (rep <= 2) & lone)[0]
o = s[np.argsort(-A[s, 2])][:12]
say('strongest: ' + '; '.join('frame %d (%d, %d) %.0f DN over a local %.0f, touching sites at most %.0f' % (fr[i], A[i, 1], A[i, 0], A[i, 2], A[i, 4], A[i, 3]) for i in o))
np.savetxt(out.replace('.txt', '.csv'), np.c_[fr[s], A[s][:, [1, 0, 2, 3, 4]]], fmt='%d', delimiter=',', header='frame,x,y,excess_dn,touching_dn,local_dn', comments='')
open(out, 'w', newline='\n').write('\n'.join(L) + '\n')
