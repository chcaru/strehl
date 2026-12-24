"""`trial`: the same tear, cut where the wing is whole, so every way of mending gets a number. python trial.py [klein.png]

The tear is carried from the real hole by its own strip coordinates (s, t) into the whole field Sheet(V0, Vm). Every arm sees the
same crop with the same hole. Learned arms see the display values (8 bit) and draw at the crop's own size."""
import sys

import cv2
import numpy as np

from common import W, label, save, show
from strips import Sheet, lay, trace
from wing import B, HT, L, P, V0, V1, V2, WD, Vm, lum, o

wh = .2
G = lambda v, s: cv2.GaussianBlur(v, (0, 0), s)                                                     # noqa: E731
Vn = trace(lum, o([(660, 385), (720, 440), (830, 550), (930, 635), (1060, 710), (1200, 760), (1420, 785), (1600, 800)], *B))
hole = np.load(W / 'mend.npz')['hole'].astype(np.uint8)
H, ok, s, t = lay(np.repeat(hole[..., None], 3, 2).astype(np.float32), Sheet(V2, V1, 40), Sheet(V0, Vm, 40), WD, HT)
cut = (H[..., 0] > .5).astype(np.uint8)
ys, xs = np.where(cut)
cx, cy = int((xs.min() + xs.max()) / 2), int((ys.min() + ys.max()) / 2)
x0, y0 = cx - 384, max(0, cy - 384)
box = np.s_[y0:y0 + 768, x0:x0 + 768]
print('cut px', int(cut.sum()), 'crop origin in picture', x0 + 2700, y0 + 3100)
truth8 = show(P, wh)
c8 = cut[box]
full = lambda p: np.where(cut[box][..., None] > 0, p, truth8[box])                                  # noqa: E731
arms = {}
D, ok2, *_ = lay(P, Sheet(Vm, Vn, 40), Sheet(V0, Vm, 40), WD, HT)
ring = (cv2.dilate(cut, np.ones((61, 61), np.uint8)) > 0) & (cv2.dilate(cut, np.ones((9, 9), np.uint8)) == 0) & ok2
near, own = np.median(P[ring], 0), np.median(D[(cut > 0) & ok2], 0)
gain = near / own * (np.median(P[ring] @ L) / np.median(D[ring] @ L)) / ((near @ L) / (own @ L))
a = G(cv2.dilate(cut, np.ones((5, 5), np.uint8)).astype(np.float32), 2)[..., None]
arms['strip: the next field of this wing'] = show(P * (1 - a) + D * gain * a, wh)[box]
b = truth8[box].copy()
b[c8 > 0] = 0
arms['smooth fill (Telea)'] = cv2.inpaint(b, c8, 5, cv2.INPAINT_TELEA)
save(W / 'trial-in.png', b)
save(W / 'trial-mask.png', c8 * 255)
import onnxruntime as ort                                                                             # noqa: E402

opt = ort.SessionOptions()
opt.intra_op_num_threads = 1
m = cv2.dilate(c8, np.ones((5, 5), np.uint8))
se = ort.InferenceSession(str(W / 'models/lama/lama_fp32.onnx'), opt, providers=['CPUExecutionProvider'])
shp = se.get_inputs()[0].shape
q = cv2.resize(truth8[box], (512, 512), interpolation=cv2.INTER_AREA) if shp[2] == 512 else truth8[box]
mq = cv2.resize(m, q.shape[1::-1], interpolation=cv2.INTER_NEAREST)
r = se.run(None, {se.get_inputs()[0].name: (q.transpose(2, 0, 1)[None] / 255).astype(np.float32), se.get_inputs()[1].name: mq[None, None].astype(np.float32)})[0][0]
r = r.transpose(1, 2, 0)
r = np.clip(r * (255 if r.max() < 2 else 1), 0, 255).astype(np.uint8)
arms['LaMa (its 512 px, enlarged 1.5x)'] = full(cv2.resize(r, (768, 768), interpolation=cv2.INTER_CUBIC))
se = ort.InferenceSession(str(W / 'models/migan/migan_pipeline_v2.onnx'), opt, providers=['CPUExecutionProvider'])
i = se.get_inputs()
print([(k.name, k.shape, k.type) for k in i])
r = se.run(None, {i[0].name: truth8[box].transpose(2, 0, 1)[None], i[1].name: ((1 - m) * 255)[None, None].astype(np.uint8)})[0][0].transpose(1, 2, 0)
arms['MI-GAN'] = full(r)
if len(sys.argv) > 1:
    arms['FLUX.2 klein 4B'] = full(cv2.imread(sys.argv[1])[..., ::-1])
T = truth8[box]
f = lambda q: np.log(q.astype(np.float32) @ L + 4)                                                  # noqa: E731
inn = cv2.erode(c8, np.ones((9, 9), np.uint8)) > 0
band = lambda q, a, b: (G(f(q), a) - G(f(q), b))[inn]                                               # noqa: E731
print('%-36s %9s %9s %9s %9s' % ('arm', 'fine', 'mid', 'coarse err', 'veins r'))
print('(fine, mid: detail energy over the truth, 1 is right; coarse err: rms of log light at 24 px; r: likeness of the 3 to 9 px lines to the truth, 1 is right)')
tone = lambda q: G(f(q), 24)[inn]                                                                   # noqa: E731
rows = {}
for n, q in {'truth': T, **arms, 'control: another place, flat': np.full_like(T, 12)}.items():
    v = (band(q, .7, 2).std() / band(T, .7, 2).std(), band(q, 3, 9).std() / band(T, 3, 9).std(), np.sqrt(np.mean((tone(q) - tone(T)) ** 2)), np.corrcoef(band(q, 2, 6) + 1e-9 * np.arange(inn.sum()), band(T, 2, 6))[0, 1])
    rows[n] = v
    print('%-36s %9.2f %9.2f %9.2f %9.2f' % ((n,) + v))
p = [label(T, 'the truth (captured), cut line drawn')]
cv2.polylines(p[0], [k + (0, 34) for k in cv2.findContours(c8, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0]], True, (255, 170, 40), 1)
p += [label(q, n) for n, q in arms.items()]
while len(p) % 3:
    p.append(np.zeros_like(p[0]))
save(W / 'look/trial.png', np.vstack([np.hstack(p[k:k + 3]) for k in range(0, len(p), 3)]))
