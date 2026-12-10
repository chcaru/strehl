"""Lamp wander in tonight's repeated-frame captures (same focus position, same exposure).

  python tonight.py <out json> <label>=<flux npz> [...]

Per capture and shutter: every exposure (each member of each group, in time order) as the summed green
block means over a fixed set of blocks (lit, unclipped in every exposure, one block away from any clipped
block), relative to the capture's median. Reported: rms, peak to peak, largest step between consecutive
exposures, lag-1 autocorrelation, a linear drift per minute, the top-half / bottom-half ratio's rms (the
readout x ripple term), and the R/G and B/G ratio's rms and slope on the green level.
Split-half precision of the level (checkerboard halves of the blocks) is printed as the control.
"""
import json
import sys

import numpy as np
from scipy import ndimage

CH = ('R', 'G1', 'G2', 'B')


def one(path):
    z = np.load(path)
    J = json.loads(str(z['journal']))
    order = sorted(range(len(J)), key=lambda i: J[i]['at'])
    out = {}
    shutters = sorted(set(J[i]['shutter'] for i in order), reverse=True)
    for sh in shutters:
        idx = [i for i in order if J[i]['shutter'] == sh]
        B = z['blocks'][idx].astype(np.float64)                  # G, M, 4, by, bx
        C = z['clip'][idx].astype(np.float32) > 0
        G, M = B.shape[:2]
        Lg = B[:, :, 1:3].mean(2).reshape(G * M, *B.shape[3:])   # exposures, by, bx
        Lr = B[:, :, 0].reshape(G * M, *B.shape[3:])
        Lb = B[:, :, 3].reshape(G * M, *B.shape[3:])
        clip = C.reshape(G * M, *C.shape[2:])
        ok = (Lg > 30).all(0) & ~ndimage.binary_dilation(clip.any(0), iterations=1)
        by, bx = ok.shape
        yy, xx = np.mgrid[0:by, 0:bx]
        chk = (yy + xx) % 2 == 0
        s = Lg[:, ok].sum(1)
        s = s / np.median(s)
        sa, sb = Lg[:, ok & chk].sum(1), Lg[:, ok & ~chk].sum(1)
        prec = float(np.sqrt(np.mean((sa / np.median(sa) - sb / np.median(sb)) ** 2) / 2))
        top, bot = Lg[:, ok & (yy < by // 2)].sum(1), Lg[:, ok & (yy >= by // 2)].sum(1)
        tb = top / bot
        tb = tb / np.median(tb)
        rg = Lr[:, ok].sum(1) / Lg[:, ok].sum(1)
        bg = Lb[:, ok].sum(1) / Lg[:, ok].sum(1)
        rg, bg = rg / np.median(rg), bg / np.median(bg)
        w = s - 1
        t = np.repeat([J[i]['at'] / 1000.0 for i in idx], M).astype(float)
        if M > 1:   # members are spaced inside the group; the journal has the group's time only
            t = t + np.tile(np.arange(M) - (M - 1), G) * (sh + 1.1)
        d = np.diff(w)
        drift = float(np.polyfit((t - t[0]) / 60.0, w, 1)[0]) if len(w) > 3 else float('nan')
        res = {'shutter': sh, 'iso': J[idx[0]]['iso'], 'exposures': int(G * M), 'members': int(M), 'blocks': int(ok.sum()),
               't0_unix': float(t[0]), 'span_s': float(t[-1] - t[0]), 'level': w.tolist(), 'time': (t - t[0]).tolist(),
               'rms': float(w.std()), 'p2p': float(w.max() - w.min()), 'max_step': float(np.abs(d).max()),
               'step_rms': float(np.sqrt(np.mean(d ** 2))),
               'lag1': float(np.corrcoef(w[:-1], w[1:])[0, 1]) if len(w) > 3 else float('nan'),
               'drift_per_min': drift, 'split_half_precision': prec, 'top_bottom_rms': float(tb.std()),
               'top_bottom_p2p': float(tb.max() - tb.min()),
               'rg_rms': float(rg.std()), 'bg_rms': float(bg.std()),
               'rg_slope': float(np.polyfit(w, rg - 1, 1)[0]), 'bg_slope': float(np.polyfit(w, bg - 1, 1)[0])}
        out['%g' % sh] = res
    return out


if __name__ == '__main__':
    res = {}
    for arg in sys.argv[2:]:
        label, path = arg.split('=', 1)
        res[label] = one(path)
        for sh, r in res[label].items():
            import time
            print('%-16s %5s s ISO %-5s %3d exposures from %s over %4.0f s: rms %.4f p2p %.4f max step %.4f step rms %.4f lag1 %+.2f drift %+.4f/min | precision %.5f | top/bottom rms %.5f p2p %.5f | R/G rms %.5f slope %+.2f, B/G rms %.5f slope %+.2f'
                  % (label, sh, r['iso'], r['exposures'], time.strftime('%H:%M:%S', time.localtime(r['t0_unix'])), r['span_s'], r['rms'],
                     r['p2p'], r['max_step'], r['step_rms'], r['lag1'], r['drift_per_min'], r['split_half_precision'], r['top_bottom_rms'],
                     r['top_bottom_p2p'], r['rg_rms'], r['rg_slope'], r['bg_rms'], r['bg_slope']))
    json.dump(res, open(sys.argv[1], 'w'))
