from shots import *
# over all planes of a kept window: the light (smoothed by 1.2 px) in the plane where the neighbourhood is sharpest, the least light, and the sharpness itself. In steps of the shots.
win, M = sys.argv[1], sys.argv[2]; S = Shots(win, M); H, W = S.H, S.W; g = lambda a, s: cv2.GaussianBlur(a, (0, 0), s)
best = {k: np.zeros((H, W), np.float32) for k in (4, 10)}; at = {k: np.zeros((H, W), np.float32) for k in best}; pl = {k: np.zeros((H, W), np.uint8) for k in best}; low = np.full((H, W), 1e9, np.float32)
for q in range(len(S.w.numbers)):
    v = np.asarray(S.w.planes[q], np.float32); 
    if q == 0: print(win, v.shape, 'median', np.median(v[::9, ::9], (0, 1)))
    v = np.maximum(v @ np.float32(S.M), -1).mean(-1); l = g(v, 1.2); d = (g(v, 1) - g(v, 2.5)) ** 2 / np.maximum(g(v, 4), 1e-4)
    low = np.minimum(low, l)
    for k in best: c = g(d, k); m = c > best[k]; best[k][m] = c[m]; at[k][m] = l[m]; pl[k][m] = q
np.savez(f'floor-{win[:7]}.npz', low=low, at4=at[4], at10=at[10], c4=best[4], c10=best[10], p10=pl[10], x0=S.x0, y0=S.y0); print('kept', win, S.x0, S.y0, H, W, len(S.w.numbers))
