from base import *
import json
# stripes of period 2: v * (-1)^x, mean over 9x9 (after a [-1 2 -1]/4 filter): how strong, and how pure (|mean| over rms). Same with a period of 3 as a null.
def meter(v, ax):
    k = np.float32([-1, 2, -1]) / 4; h = cv2.filter2D(v, -1, k[None] if ax else k[:, None], borderType=cv2.BORDER_REFLECT_101)
    s = np.float32(1 - 2 * (np.arange(v.shape[ax]) % 2)); s = s[None] if ax else s[:, None]
    A = np.abs(cv2.blur(h * s, (9, 9))); R = np.sqrt(np.maximum(cv2.blur(h * h, (9, 9)), 1e-12)); L = cv2.blur(v, (9, 9)); return A, R, L
def run(a, lin, dx=0, dy=0, H=9143, W=6698, bright=.12):
    got = []; tot = 0
    for y in range(0, H, 512):
        y0, y1 = max(y - 8, 0), min(y + 520, H); Y0, Y1 = max(y0 + dy, 0), min(y1 + dy, a.shape[0]); X0, X1 = max(dx, 0), min(W + dx, a.shape[1])
        if Y1 - Y0 < 20: continue
        c = np.asarray(a[Y0:Y1, X0:X1], np.float32); v = np.sqrt(np.maximum(c if lin else (c / 65535) ** 2.2, 0)).mean(-1)
        for ax in (1, 0):
            A, R, L = meter(v, ax); ok = (A > .02 * L) & (A > .75 * R) & (L > bright * SC); ok = ok[4::8, 4::8]
            if ax: tot += int((L > bright * SC)[4::8, 4::8].sum())
            ys, xs = np.nonzero(ok); got += [(int(j * 8 + 4 + X0 - dx), int(i * 8 + 4 + Y0 - dy), 'columns' if ax else 'rows', round(float((A / L)[i * 8 + 4, j * 8 + 4]), 3)) for i, j in zip(ys, xs)]
    return sorted(set(got)), tot
res = {}
for name, p, lin, dx, dy in (('merge chosen', M0, 1, -44, 181), ('merge newer', M1, 1, -44, 181), ('chosen', CH, 0, 0, 0), ('newer', NEW, 0, 0, 0)):
    a = up(p) if lin else mm(p); SC = 1.
    q = np.asarray(a[::23, ::23], np.float32); SC = float(np.percentile(np.sqrt(np.maximum(q if lin else (q / 65535) ** 2.2, 0)).mean(-1), 95)); r, t = run(a, lin, dx, dy); res[name] = r
    print(f'{name:13} 95 % light {SC:.3f}; cells of 8 px looked at {t:,}; striped {len(r):,} ({100*len(r)/t:.2f} %), columns {sum(x[2]=="columns" for x in r)}, rows {sum(x[2]=="rows" for x in r)}, median depth {np.median([x[3] for x in r]) if r else 0}', flush=True)
json.dump(res, open('g4.json', 'w'))
S = {k: {x[:3] for x in v} for k, v in res.items()}
print('chosen cells that the merge has too', len(S['chosen'] & S['merge chosen']), 'newer cells that its merge has', len(S['newer'] & S['merge newer']), 'both finished', len(S['chosen'] & S['newer']))
