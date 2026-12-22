"""Review of qf-closeupp0: the ground of the close-up at the owner's settings.
python -I ground.py <close-up master> <finished avif> <published avif> <reg survey -> published> <out txt> <map png>
The animal is found in the close-up's own master (green over 0.0015 after a 2 px blur, holes and specks under 400 px dropped),
not from the finished file, so the finish cannot hide its own spill. Distance from it in close-up px. Light under 0.05
nits is called black; exactly 0 is told apart. The published picture is read at the same distances on the animal's scale."""
import json, sys
import cv2, numpy as np, tifffile
sys.path.insert(0, 'C:/strehl-scratch/impl/wt/qf-closeupp0/experiments/quality-fixes-2026-12-18/qf-closeupp0/scripts')
sys.dont_write_bytecode = True
import pairs as P
from PIL import Image
m = tifffile.imread(sys.argv[1])[..., 1]; f = P.load(sys.argv[2]); L = []
def say(s): L.append(s); print(s, flush=True)
def animal(g, t, lo):
    b = (cv2.GaussianBlur(g, (0, 0), 2) > t).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(b); keep = np.zeros(n, bool); keep[1:] = st[1:, 4] > lo
    a = keep[lab]
    n, lab, st, _ = cv2.connectedComponentsWithStats((~a).astype(np.uint8)); big = np.zeros(n, bool); big[1:] = st[1:, 4] > 40000
    return ~big[lab]
A = animal(m, .0015, 400); d = cv2.distanceTransform((~A).astype(np.uint8), cv2.DIST_L2, 5)
say('animal %.1f %% of the frame, open ground %.1f %%' % (100 * A.mean(), 100 * (~A).mean()))
top = f.max(-1); w = f @ P.LUM
say('distance from the animal, px | share exactly 0 | share under 0.05 nits | light of the rest, median and 99 % (nits) | share over 0.5 nits | master green median')
for a, b in ((1, 10), (10, 30), (30, 60), (60, 100), (100, 150), (150, 200), (200, 300), (300, 600), (600, 1200), (1200, 9999)):
    q = (d > a) & (d <= b)
    if q.sum() < 1000: continue
    t = top[q]; r = t[t >= .05]
    say('%5d to %5d | %.4f | %.4f | %.2f %.2f | %.5f | %.6f' % (a, b, (t <= 0).mean(), (t < .05).mean(), np.median(r) if r.size else 0, np.percentile(r, 99) if r.size else 0, (t > .5).mean(), np.median(m[q])))
q = (~A); say('all open ground: exactly 0 %.4f, under 0.05 nits %.4f, over 0.5 nits %.5f' % ((top[q] <= 0).mean(), (top[q] < .05).mean(), (top[q] > .5).mean()))
n, lab, st, c = cv2.connectedComponentsWithStats((~A).astype(np.uint8)); G = np.isin(lab, np.nonzero(st[:, 4] > 1000000)[0]) & ~A
say('the open ground proper (its pieces over 1,000,000 px, %.1f %% of the frame): exactly 0 %.4f, under 0.05 nits %.4f; over 60 px from the animal: %.5f, %.5f; over 200 px: %.5f, %.5f' % (100 * G.mean(), *[v for k in (0, 60, 200) for v in ((top[G & (d > k)] <= 0).mean(), (top[G & (d > k)] < .05).mean())]))
g = G & (d > 60) & (top >= .05); n, lab, st, c = cv2.connectedComponentsWithStats(cv2.dilate(g.astype(np.uint8), np.ones((9, 9)))); o = np.argsort(-st[1:, 4])[:12] + 1
say('largest lit areas on it over 60 px from the animal: ' + '; '.join('(%d, %d) %d px, brightest %.2f nits' % (*c[i], st[i, 4], top[lab == i].max()) for i in o))
# the published picture on the same places
a = P.load(sys.argv[3]); M = np.array(json.load(open(sys.argv[4]))['M_close_to_wide'])
p = cv2.warpAffine(a.max(-1), M, (9504, 6336), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP)
AP = cv2.erode((p <= .05).astype(np.uint8), np.ones((3, 3)))
say('published, same frame: exactly dark (under 0.05 nits) %.3f of the frame; the close-up %.3f; lit in the close-up where the published is dark: %.4f; dark where the published is lit: %.4f' % ((p < .05).mean(), (top < .05).mean(), ((top >= .05) & (p < .05)).mean(), ((top < .05) & (p >= .05)).mean()))
u = (d > 60) & (p >= .05); say('published light in what is open ground over 60 px from the animal: %.4f of it' % (u.sum() / (d > 60).sum()))
im = np.zeros((*top.shape, 3), np.uint8); im[A] = (70, 70, 70); im[(~A) & (top < .05)] = (0, 0, 60); im[(~A) & (top >= .05)] = (255, 160, 0); im[(~A) & (top >= .5)] = (255, 0, 0)
Image.fromarray(im[::6, ::6]).save(sys.argv[6])
open(sys.argv[5], 'w', newline='\n').write('\n'.join(L) + '\n')
