"""Which one-frame particle hits (the review's list, tables/specks.csv: a lone bright site in one raw frame, quiet in all
others) show on the animal in the finished picture? Each is carried to the picture by the placement table; it shows when
the picture has a small bright peak there (over 10 nits, 4 times the median of the 31 px around, 1 to 6 px wide).
python hitsonbody.py <avif> <out json>"""
import csv, json, sys
sys.dont_write_bytecode = True
Q = 'C:/strehl-scratch/impl/wt/qf-closeupfinish/experiments/quality-fixes-2026-12-18/'
sys.path.insert(0, Q + 'qf-closeupp0/scripts')
import numpy as np
import pairs as P
W, H, K = 9504, 6336, 0.9444
rows = list(csv.DictReader(open(Q + 'qf-closeupp0/tables/placement/svp-frames.csv')))
h = np.loadtxt(Q + 'reviews/qf-closeupp0/tables/specks.csv', delimiter=',', skiprows=1)
top = P.load(sys.argv[1]).max(-1)
out = []
for fr, sx, sy, ex, touch, loc in h:
    r = rows[int(fr)]; s, tx, ty = 1 + float(r['g']), float(r['tx']), float(r['ty'])
    x, y = ((q - c / 2 + .5 - 2 * t) / (K * s) + c / 2 - .5 for q, c, t in ((sx, W, tx), (sy, H, ty)))
    x, y = int(round(x)), int(round(y))
    if not (16 < x < W - 16 and 16 < y < H - 16):
        continue
    c = top[y - 3:y + 4, x - 3:x + 4]; pk = float(c.max())
    if pk < 10:
        continue
    b = top[y - 15:y + 16, x - 15:x + 16]; med = float(np.median(b))
    if pk < 4 * med + 5:
        continue
    j = np.unravel_index(np.argmax(c), c.shape); X, Y = x - 3 + j[1], y - 3 + j[0]
    w = int((top[Y - 6:Y + 7, X - 6:X + 7] > pk / 2).sum())
    if w <= 14:
        out.append(dict(x=int(X), y=int(Y), frame=int(fr), dn=int(ex), local_dn=int(loc), peak=round(pk, 1), around=round(med, 2), px=w))
out.sort(key=lambda r: -r['peak'] / (r['around'] + 1))
json.dump(out, open(sys.argv[2], 'w'), indent=0)
print(len(h), 'hits,', len(out), 'show a small peak')
for r in out[:45]: print(r)
