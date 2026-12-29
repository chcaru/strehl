"""The two counts again, by my own code, and the same count with the list slid by whole blue rows: if the rows are the cause, only the true place of the list has the bars."""
from base import *
import collections, json, sys
SL = [0, 1, 2, -2, 4, -4, 6, -6, 12, -12, 18, -18, 30, -30]; C = {s: np.zeros((3, 4), np.int64) for s in SL}; per = np.zeros((6, 3), np.int64); PL = []; COL = np.zeros((6, 2), np.int64)
for n in range(0, len(NUM), int(sys.argv[1]) if len(sys.argv) > 1 else 2):
    v = np.maximum(plane(n) @ M, 1); g, b = v[..., 1], v[..., 2]; q = g / np.maximum(b, 20); L, A, R = q[:, :-2], q[:, 1:-1], q[:, 2:]
    lit = np.minimum(b[:, :-2], b[:, 2:]) > 1000; one = lit & (A > 1) & (L < 1) & (R < 1); s = A / np.maximum(np.maximum(L, R), .02); blue = lit & (np.minimum(L, R) / np.maximum(A, .02) >= 1.5)
    row, col = sensor(NUM[n], True); row = row[1:-1]; near = abs(row - np.rint(row)) < .25; cols = [m.sum(0) for m in (lit, one & (s >= 1.1), one & (s >= 1.5), blue)]
    for sh in SL:
        k = kind(row, sh)
        for e in range(3): C[sh][e] += [int(c[near & (k == e)].sum()) for c in cols]
    k0 = kind(row); f = feeds(row); c5 = cols[2]
    for e in range(6): m = near & (np.rint(row).astype(int) % 6 == e); per[e] += [int(cols[0][m].sum()), int(c5[m].sum()), int(c5[m & (k0 == 0)].sum())]
    PL.append([NUM[n]] + [int(cols[2][near & (k0 == e)].sum()) for e in range(3)])
    # level bars: the same across the other way, by the sensor's column
    L, A, R = q[:-2], q[1:-1], q[2:]; lit = np.minimum(b[:-2], b[2:]) > 1000; one = lit & (A > 1) & (L < 1) & (R < 1) & (A / np.maximum(np.maximum(L, R), .02) >= 1.5); cc = np.rint(col[1:-1]).astype(int); nc = abs(col[1:-1] - np.rint(col[1:-1])) < .25
    for e in range(6): m = nc & (cc % 6 == e); COL[e] += [int(lit[m].sum()), int(one[m].sum())]
print('list slid by (sensor rows) | share of lit px on filled rows | in a million lights, standing out by half: filled, same rest, others | counts | too blue by half: filled, same, others')
for s in SL: c = C[s]; print(f'{s:4} | {c[0, 0] / c[:, 0].sum():.3f} |', *['%.1f' % v for v in 1e6 * c[:, 2] / np.maximum(c[:, 0], 1)], '|', c[:, 2].tolist(), '|', *['%.1f' % v for v in 1e6 * c[:, 3] / np.maximum(c[:, 0], 1)], '| by a tenth', *['%.0f' % v for v in 1e6 * c[:, 1] / np.maximum(c[:, 0], 1)])
print('by output row modulo 6: lights, bars of half, of them on filled rows', per.tolist()); print('level bars of half by the sensor column modulo 6 (lights, bars), a million:', [[int(a), int(b), round(1e6 * b / a, 1)] for a, b in COL])
p = np.array(PL); print('planes with a bar of half', int((p[:, 1:].sum(1) > 0).sum()), 'of', len(p), '; the ten fullest hold', int(np.sort(p[:, 1])[::-1][:10].sum()), 'of', int(p[:, 1].sum()))
