import sys, numpy as np, cv2
sys.path.insert(0, r"C:/strehl-scratch/impl/wt/qh-review-depth/experiments/quality-hunt-2026-12-18/reviews/qh-depth/scripts")
import bandpower as bp
pic = bp.picture()
L = r"C:/strehl-scratch/impl/qh-depth/work"
views = {s: cv2.imread(f"{L}/pair/n11-lf-{s}.png")[..., ::-1] for s in ("left", "right")}
con = np.load(f"{L}/n11-fd15.npz")["con"][608:608 + 2560, 0:2560]
out = []
for scale in (1, 0.5358):
    p, v, c = pic, views, con
    if scale != 1:
        n = int(round(2560 * scale))
        p = cv2.resize(pic, (n, n), interpolation=cv2.INTER_AREA)
        v = {k: cv2.resize(a, (n, n), interpolation=cv2.INTER_AREA) for k, a in views.items()}
        c = cv2.resize(con, (n, n), interpolation=cv2.INTER_NEAREST)
    g = p[..., 1].astype(np.float32)
    res = {"left": [], "right": []}
    ws = 128
    for y in range(32, g.shape[0] - ws - 32, ws // 2):
        for x in range(32, g.shape[1] - ws - 32, ws // 2):
            if (c[y:y + ws, x:x + ws] >= 20).mean() >= 0.8:
                for s in res:
                    res[s].append(bp.transfer(v[s][y:y + ws, x:x + ws, 1].astype(np.float32), g[y:y + ws, x:x + ws].copy()))
    for s in res:
        a = np.array(res[s])
        out.append(f"scale {scale}: {s} view gain median " + ", ".join(f"{q:.2f}" for q in np.median(a[..., 0], 0))
                   + "; coherence^2 " + ", ".join(f"{q:.2f}" for q in np.median(a[..., 1], 0)) + f" ({len(a)} windows)")
print("\n".join(out)); open(sys.argv[1], "w").write("\n".join(out) + "\n")
