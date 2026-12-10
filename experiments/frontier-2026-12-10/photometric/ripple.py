"""The ripple line by shutter time in one capture of repeated groups (rows.py's member-ratio spectrum, per shutter).

  python ripple.py <out json> <flux npz> [min level DN]
"""
import json, sys
import numpy as np
z = np.load(sys.argv[2]); J = json.loads(str(z['journal']))
floor = float(sys.argv[3]) if len(sys.argv) > 3 else 4.0
res = {}
for sh in sorted(set(j['shutter'] for j in J)):
    idx = [i for i, j in enumerate(J) if j['shutter'] == sh]
    R = z['rows'][idx].astype(float)[:, :, 1:3].mean(2)
    nr = R.shape[2]; pad = 8 * nr
    acc = np.zeros(pad // 2 + 1); n = 0; lvl = []; over = []
    for g in range(R.shape[0]):
        a = R[g, 0]
        ok = a > floor
        if ok.mean() < 0.5:
            continue
        lvl.append(float(np.median(a[ok])))
        for m in range(1, R.shape[1]):
            p = np.where(ok, R[g, m] / np.maximum(a, 1e-3), np.nan)
            k = np.nanmedian(p); over.append(k)
            p = np.clip(p / k - 1, -0.2, 0.2)
            x = np.arange(nr)
            c = np.polyfit(x[ok], p[ok], 2)
            p = np.where(ok, p - np.polyval(c, x), 0.0)
            f = np.abs(np.fft.rfft(p * np.hanning(nr), pad)) * 4 / max(ok.sum(), 1) * (nr / max(ok.sum(), 1)) ** 0
            acc += f ** 2; n += 1
    if not n:
        print('%8.4f s: rows too dark' % sh); continue
    f = np.sqrt(acc / n); cyc = np.arange(len(f)) * nr / pad
    band = (cyc > 3) & (cyc < 60)
    j = int(np.argmax(np.where(band, f, 0)))
    j12 = int(np.argmin(np.abs(cyc - 12.1)))
    T = sh * 120.0
    res['%g' % sh] = {'pairs': n, 'level': float(np.median(lvl)), 'line_cycles': float(cyc[j]), 'line_amp': float(f[j]), 'amp_at_12': float(f[j12]),
                      'band_median': float(np.median(f[band])), 'periods_120hz': T, 'sinc': float(abs(np.sinc(T))),
                      'member_ratio_rms': float(np.std(over))}
    print('%8.4f s (%.2f periods of 120 Hz, sinc %.3f; row level %5.0f DN, %2d pairs): strongest line %5.1f cycles/frame %.4f %% | at 12.1 cycles %.4f %% | band median %.4f %% | member ratio rms %.3f %%'
          % (sh, T, abs(np.sinc(T)), np.median(lvl), n, cyc[j], 100 * f[j], 100 * f[j12], 100 * np.median(f[band]), 100 * np.std(over)))
json.dump(res, open(sys.argv[1], 'w'))
