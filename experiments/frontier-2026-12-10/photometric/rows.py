"""The readout x lamp-ripple term by exposure time: row profiles of member ratios inside four-shot groups.

  python rows.py <out json> <label>=<flux npz> [...]

Inside one group the four members see the same scene (moved by one photosite) a second or so apart, so the
ratio of two members' row-bin means (16 lattice rows, all columns, greens) cancels the scene and leaves
(a) the members' overall brightness ratio and (b) anything that varies down the frame: the electronic
shutter reads rows one after another, so a lamp ripple that the exposure does not average out prints a
pattern by row, different in each member.

Per tier and shutter, over all groups and members 2-4 against member 1: the overall ratio's rms (the wander
between consecutive exposures), and of the row profile divided by its median: the robust rms over rows,
the peak to peak of its 5-bin running median, the top-half over bottom-half ratio, and the strongest
period (bins) of its spectrum with that line's amplitude. Rows where member 1's bin mean is under 8 DN are
left out. Noise floor: the same statistic for a synthetic profile with the bin means' shot + read noise
(printed as `floor`).
"""
import json
import sys

import numpy as np


def robust_rms(x):
    return float(1.4826 * np.median(np.abs(x - np.median(x))))


def one(path):
    z = np.load(path)
    J = json.loads(str(z['journal']))
    rows = z['rows'].astype(np.float64)          # G, M, 4, nr
    out = {}
    keys = sorted(set((j['tier'], j['shutter'], j['iso']) for j in J), key=lambda k: -k[1])
    for tier, sh, iso in keys:
        idx = [i for i, j in enumerate(J) if (j['tier'], j['shutter'], j['iso']) == (tier, sh, iso)]
        R = rows[idx][:, :, 1:3].mean(2)         # G, M, nr  greens
        if R.shape[1] < 2:
            continue
        over, rms, p2p, tb, per, amp, floor = [], [], [], [], [], [], []
        nr = R.shape[2]
        gain = 0.004 * iso                        # DN per electron
        read = 1.05 if iso < 400 else 3.15 * iso / 800.0
        for g in range(R.shape[0]):
            a = R[g, 0]
            ok = a > 8
            if ok.sum() < nr // 2:
                continue
            for m in range(1, R.shape[1]):
                r = R[g, m] / np.where(ok, a, 1.0)
                k = np.median(r[ok])
                over.append(k)
                p = np.where(ok, r / k - 1, 0.0)
                rms.append(robust_rms(p[ok]))
                sm = np.array([np.median(p[max(0, i - 2):i + 3]) for i in range(nr)])
                p2p.append(float(sm[ok].max() - sm[ok].min()))
                tb.append(float((1 + p[:nr // 2][ok[:nr // 2]].mean()) / (1 + p[nr // 2:][ok[nr // 2:]].mean()) - 1))
                f = np.abs(np.fft.rfft((p - p[ok].mean()) * ok * np.hanning(nr)))
                f[:2] = 0
                j = int(np.argmax(f))
                per.append(nr / j if j else float('inf'))
                amp.append(float(4 * f[j] / max(ok.sum(), 1)))
                # noise of a bin-mean ratio: 16 rows x 4752 columns x 2 greens per bin
                n = 16 * 4752 * 2
                sd = np.sqrt((gain * a[ok] + read ** 2) / n) / a[ok]
                floor.append(float(np.sqrt(2) * np.median(sd)))
        if not rms:
            continue
        over = np.array(over)
        out['%s %g s ISO %s' % (tier, sh, iso)] = {
            'tier': tier, 'shutter': sh, 'iso': iso, 'groups': len(idx), 'pairs': len(rms),
            'member_ratio_rms': float(np.std(over)), 'member_ratio_max': float(np.abs(over - 1).max()),
            'row_rms_median': float(np.median(rms)), 'row_rms_p90': float(np.percentile(rms, 90)),
            'row_p2p_median': float(np.median(p2p)), 'row_p2p_p90': float(np.percentile(p2p, 90)),
            'top_bottom_rms': float(np.std(tb)), 'top_bottom_max': float(np.abs(tb).max()),
            'period_bins_median': float(np.median(per)), 'line_amp_median': float(np.median(amp)),
            'noise_floor_rms': float(np.median(floor))}
    return out


if __name__ == '__main__':
    res = {}
    for arg in sys.argv[2:]:
        label, path = arg.split('=', 1)
        res[label] = one(path)
        for k, r in res[label].items():
            print('%-10s %-28s pairs %4d | member ratio rms %.4f max %.4f | row profile rms %.5f (p90 %.5f; floor %.5f) p2p %.4f (p90 %.4f) | top/bottom rms %.5f max %.5f | period %.0f bins, line %.5f'
                  % (label, k, r['pairs'], r['member_ratio_rms'], r['member_ratio_max'], r['row_rms_median'], r['row_rms_p90'],
                     r['noise_floor_rms'], r['row_p2p_median'], r['row_p2p_p90'], r['top_bottom_rms'], r['top_bottom_max'],
                     r['period_bins_median'], r['line_amp_median']))
    json.dump(res, open(sys.argv[1], 'w'))
