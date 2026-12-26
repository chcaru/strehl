"""The windows cut out of the engine's masters, brought to the shots' DN by one 3 x 3 matrix fitted where the mask is 0.  WIN=.. python cut.py"""
import os, pathlib, numpy as np, cv2, tifffile; from orient import AT
W = os.environ['WIN']; O = pathlib.Path('G:/strehl-work/qf-review-pitfit/out'); G = 'G:/strehl-work/qf-glintring/out/'; S = 'C:/strehl-scratch/impl/qf-sternocera/stage-c/out/'
F = dict(scarab=dict(off=G + 'off-gs', on=G + 'unset-gs', ring=G + 'ring-gs'), dragonfly=dict(off=G + 'off-dfly', on=G + 'unset-dfly', ring=G + 'ring-dfly'), beetle=dict(off=S + 'Anolayer', on=S + 'A', ring=G + 'ring2-sternA'))[W]
t = np.load(f'G:/strehl-work/qf-pitdiscs/ref/{W}-today.npy', mmap_mode='r'); h, wd = t.shape[:2]; X, Y = AT[W]; m = np.load(O / f'{W}-mask.npy'); C = {}
for n, f in F.items(): a = tifffile.memmap(f + '/master.tiff', mode='r'); w = a.shape[1]; C[n] = np.rot90(np.asarray(a[X:X + wd, w - Y - h:w - Y]).astype(np.float32)).copy()
far = cv2.dilate((m > 0).astype(np.uint8), np.ones((9, 9), np.uint8)) == 0; far[:80] = far[-80:] = False; far[:, :80] = far[:, -80:] = False; i = np.flatnonzero(far)[::7]
a = C['off'].reshape(-1, 3)[i].astype(float); b = np.asarray(t).reshape(-1, 3)[i].astype(float); k = (b.max(1) < 6000) & (b.min(1) > 20); K = np.linalg.lstsq(a[k] / b[k][:, 1:2], b[k] / b[k][:, 1:2], rcond=None)[0]; e = np.abs(a[k] @ K / b[k] - 1)
s = np.s_[h // 2 - 500:h // 2 + 500, wd // 2 - 500:wd // 2 + 500]; p = [np.log(np.maximum(cv2.GaussianBlur(np.ascontiguousarray(x[s][..., 1]).astype(np.float32), (0, 0), 1), .001)) for x in (t, C['off'] @ K.astype(np.float32))]; hp = [x - cv2.GaussianBlur(x, (0, 0), 8) for x in p]; sh = cv2.phaseCorrelate(np.float64(hp[0]), np.float64(hp[1]))
print(W, t.shape, 'fit on %d px; green off by %.3f %.3f (50, 90 %%); shift against the merge of the window %.2f %.2f px; on - off outside the mask: %s' % (k.sum(), *np.quantile(e[:, 1], (.5, .9)), *sh[0], ['%s 99 %% %.4f' % (n, np.quantile(np.abs(C[n][far][::7, 1] / np.maximum(C['off'][far][::7, 1], 1e-6) - 1), .99)) for n in ('on', 'ring')]))
for n in C: np.save(O / f'{W}-m-{n}.npy', C[n] @ K.astype(np.float32))
