"""Is the colour the burnt glints take with the roll-off off the true one? The survey's 1/25 s shots are not pinned.
python -I kneetruth.py <truth.npz of shortframes.py> <out txt>
At each place the 24 x 24 raw sites round the glint, in the 1.3 s frame where it burns most and in the 1/25 s frame of the
same plane or the next: quads whose 1.3 s sites pin (over 15,300 DN over black) are averaged per colour, in the 1.3 s frame
as they are (what the stack is given) and in the 1/25 s frame round its own brightest quads of the same number (the glint may
sit a site or two away). Then as-shot white balance and the camera's matrix, as the engine does. The hue is that of the
coded colour, in degrees (0 red, 60 yellow, 120 green, 180 cyan, 240 blue). Control: quads near by that are bright and not
pinned must give the same hue in both frames."""
import colorsys, sys
import numpy as np, rawpy
sys.path.insert(0, 'C:/strehl-scratch/impl/wt/qf-closeupfinish/experiments/quality-fixes-2026-12-18/qf-closeupp0/scripts')
XYZ = np.array([[.4124564, .3575761, .1804375], [.2126729, .7151522, .0721750], [.0193339, .1191920, .9503041]])
CAM = np.array(eval(open('C:/strehl-scratch/impl/qf-closeupfinish/work/cam.txt').read()))   # XYZ to camera, D65, from the raw file
c = CAM @ XYZ; M = np.linalg.inv(c / c.sum(1, keepdims=True)); WB = np.array([1.7842, 1, 2.5732])   # the render log's as-shot balance
def quads(a): return np.stack([a[0::2, 0::2], (a[0::2, 1::2] + a[1::2, 0::2]) / 2, a[1::2, 1::2]], -1).astype(float)
def colour(cam):
    v = np.clip(M @ (cam * WB), 0, None); v = v / max(v.max(), 1e-9); h, l, s = colorsys.rgb_to_hls(*(v ** (1 / 2.2))); return h * 360, v
def turn(a, b): return (b - a + 180) % 360 - 180
z = np.load(sys.argv[1]); L = []; T = []; CT = []
def say(s): L.append(s); print(s)
say('place | pinned quads, channels pinned (R G B, share of them) | hue true, hue as the stack is given it, turn | true colour, given colour (linear, largest 1)')
for k in sorted({n.rsplit('_', 1)[0] for n in z.files}):
    a, b = quads(z[k + '_long']), quads(z[k + '_short']); p = (a >= 15300).any(-1); n = int(p.sum())
    if n < 2: continue
    o = np.argsort(-b.sum(-1), axis=None)[:n]; t = b.reshape(-1, 3)[o].mean(0); g = a[p].mean(0)
    (h1, v1), (h2, v2) = colour(t), colour(g); T.append((turn(h1, h2), h1, h2, *v1, *v2))
    q = (~p) & (a.max(-1) > 3000) & (a.max(-1) < 12000)
    if q.sum() >= 8:
        CT.append(turn(colour(b[q].mean(0))[0], colour(a[q].mean(0))[0]))
    say('(%s) | %d, %s | %.0f, %.0f, %+.0f | %s, %s' % (k.replace('_', ', '), n, ' '.join('%.2f' % s for s in (a[p] >= 15300).mean(0)), h1, h2, T[-1][0], np.round(v1, 2), np.round(v2, 2)))
T = np.array(T); CT = np.array(CT)
say('control, bright quads not pinned: %d places, turn median %+.1f, median size %.1f, 90 %% size %.1f' % (len(CT), np.median(CT), np.median(abs(CT)), np.percentile(abs(CT), 90)))
for nm, lo, hi in (('true red to yellow (under 65)', -1, 65), ('true yellow-green to green (65 to 165)', 65, 165), ('true cyan (165 to 205)', 165, 205), ('true blue (205 to 285)', 205, 285), ('true violet to red (over 285)', 285, 361)):
    q = (T[:, 1] >= lo) & (T[:, 1] < hi)
    if q.any(): say('%s: %d places, turn median %+.0f, quarters %+.0f to %+.0f; mean true hue %.0f, given %.0f' % (nm, q.sum(), *np.percentile(T[q, 0], (50, 25, 75)), T[q, 1].mean(), T[q, 2].mean()))
say('all: %d places, size of the turn median %.0f, 90 %% %.0f; under 15 degrees %d, over 30 degrees %d' % (len(T), np.median(abs(T[:, 0])), np.percentile(abs(T[:, 0]), 90), (abs(T[:, 0]) < 15).sum(), (abs(T[:, 0]) > 30).sum()))
open(sys.argv[2], 'w', newline='\n').write('\n'.join(L) + '\n')
