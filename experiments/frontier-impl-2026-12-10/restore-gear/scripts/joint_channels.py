"""Lane restore-gear, round 7, part B1: the joint fit with a channel that carries no cutoff information left out, on
every stack at hand that measures its own cutoff today.

  python joint_channels.py > results/round7/joint-channels.txt

Inputs: the gear probes (each usable tile's reference spectra) of round 2 (`results/round2/probes/`, today's gate:
product, butterfly, g, B1, B5, B6, held, furnace, dense 1 to 4) and rig night 3 (`results/night3/probes/`: n1, n4).
Fits are floor.py's ports of the engine's (VERIFIED equal there). Leaving a channel out of the joint fit is done as
the engine's own `fit_cutoff_joint` would do it given an all-zero spectrum for that channel: its residual is then 0 at
every candidate, so it adds nothing (the experiment switch STREHL_RESTORE_JOINT_CHANNELS does exactly this).

Per stack and channel:
  own      the channel's own fit (fit_cutoff, today's grid);
  zero     the cube-root zero of its pooled spectrum near its own fit (floor.py), '-' when the spectrum does not fall;
  S/N      the pooled reference signal over noise power (count-weighted, as the screen's check) in 0.20-0.30,
           0.30-0.40 and 0.40-0.47 cycles/px, and from the channel's diffraction-scaled cutoff (joint green x
           wavelength ratio) to 0.47: its signal past its own cutoff;
  scaled   green's own fit x 535 / wavelength: where diffraction puts this channel's cutoff.
Joint fits: shipped (R, G, B), without blue (R, G), without red (G, B), green alone (G), and two stated rules:
  rule S (a signal floor): leave out a channel whose S/N in 0.30-0.47 cycles/px is under 0.25;
  rule Z (a visible zero; the experiment switch's `visible`): leave out a channel whose cube-root zero is absent or
         lies past the fit window's end (0.49 cycles/px); green always stays. A channel whose spectrum does not fall to
         zero inside the window carries no information on where its cutoff is.
Against the DERIVED physical cutoff at the stack's focus (floor.py `physical`).
"""
import gzip
import importlib.util
import json
import pathlib

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
RES = HERE.parents[0] / 'results'
_s = importlib.util.spec_from_file_location('floor', HERE / 'floor.py')
F = importlib.util.module_from_spec(_s)
_s.loader.exec_module(F)
C = F.C
_f = np.fft.fftfreq(256)
_b = np.minimum((np.hypot(_f[:, None], _f[None, :]) / 0.01).astype(int), 72)
COUNT = np.bincount(_b.ravel(), minlength=73)[:72].astype(float)
WL = F.WL
STACKS = [('product', 'round2', 'prod-A'), ('butterfly', 'round2', 'bf-A'), ('g', 'round2', 'g-A'),
          ('B1', 'round2', 'b1-A'), ('B5', 'round2', 'b5-A'), ('B6', 'round2', 'b6-A'),
          ('held', 'round2', 'held-A'), ('furnace', 'round2', 'furn-A'), ('dense 1', 'round2', 'dn1-A'),
          ('dense 2', 'round2', 'dn2-A'), ('dense 3', 'round2', 'dn3-A'), ('dense 4', 'round2', 'dn4-A'),
          ('beetle n1', 'night3', 'n1-A'), ('beetle n4', 'night3', 'n4-A')]
SNR_FLOOR = 0.25
ZERO_MAX = 0.49


def snr(sig, noi, lo, hi):
    m = (C >= lo) & (C < hi)
    if not m.any():
        return None
    return float((COUNT[m] * sig[m]).sum() / max((COUNT[m] * np.maximum(noi[m], 0)).sum(), 1e-30))


def joint(sig, use, m):
    return F.fit_joint([s if u else np.zeros_like(s) for s, u in zip(sig, use)], 0.40, m)


def main():
    out = {}
    print('Joint green fit: shipped (RGB) / without blue (RG) / without red (GB) / green alone (G) / rule S / rule Z;')
    print('each against the DERIVED physical cutoff (lower-upper). Per channel: own fit, cube-root zero, S/N in')
    print('0.20-0.30 / 0.30-0.40 / 0.40-0.47 and past its own scaled cutoff, and the scaled cutoff from green\'s own fit.')
    for name, rnd, tag in STACKS:
        v = json.loads(gzip.decompress((RES / rnd / 'probes' / (tag + '.json.gz')).read_bytes()))
        T = v['tiles']
        sig = [np.mean([np.array(t['reference'][c]['signal']) for t in T], axis=0) for c in range(3)]
        noi = [np.mean([np.array(t['reference'][c]['noise']) for t in T], axis=0) for c in range(3)]
        m = F.window(sig[1], noi[1], False)
        own = [F.fit_cutoff(sig[c], 0.40, F.window(sig[c], noi[c], False))[0] for c in range(3)]
        j = {k: joint(sig, u, m) for k, u in (('RGB', (1, 1, 1)), ('RG', (1, 1, 0)), ('GB', (0, 1, 1)),
                                              ('G', (0, 1, 0)))}
        scaled = [own[1] * WL[1] / WL[c] for c in range(3)]
        ch = []
        for c in range(3):
            fc = j['RGB'] * WL[1] / WL[c]
            ch.append(dict(own=own[c], zero=F.cube_root(sig[c], own[c]), scaled=scaled[c],
                           snr=[snr(sig[c], noi[c], a, b) for a, b in ((0.20, 0.30), (0.30, 0.40), (0.40, 0.47))],
                           snr_upper=snr(sig[c], noi[c], 0.30, 0.47), past=snr(sig[c], noi[c], fc, 0.47)))
        use_s = tuple(int(ch[c]['snr_upper'] is not None and ch[c]['snr_upper'] >= SNR_FLOOR) for c in range(3))
        use_v = tuple(int(c == 1 or (ch[c]['zero'] is not None and ch[c]['zero'] < ZERO_MAX)) for c in range(3))
        j['S'] = joint(sig, use_s, m) if use_s[1] or sum(use_s) else float('nan')
        j['V'] = joint(sig, use_v, m) if sum(use_v) else float('nan')
        lo, hi = F.physical(v['source']['focus'])
        out[name] = dict(focus=v['source']['focus'], tiles=len(T), physical=[lo, hi], joint=j, channels=ch,
                         rule_S=use_s, rule_Z=use_v)
        print()
        print('%-10s focus %5.0f, %3d tiles, DERIVED physical green %.3f-%.3f' % (name, v['source']['focus'], len(T),
                                                                               lo, hi))
        print('  joint: RGB %.3f (%.2f-%.2f) | RG %.3f (%.2f-%.2f) | GB %.3f | G %.3f | rule S %s %.3f | rule Z %s %.3f'
              % (j['RGB'], j['RGB'] / hi, j['RGB'] / lo, j['RG'], j['RG'] / hi, j['RG'] / lo, j['GB'], j['G'],
                 ''.join('RGB'[c] for c in range(3) if use_s[c]), j['S'],
                 ''.join('RGB'[c] for c in range(3) if use_v[c]), j['V']))
        for c, k in enumerate('RGB'):
            x = ch[c]
            print('  %s: own %.3f, zero %s, scaled %.3f | S/N %s | 0.30-0.47 %.2f | past own cutoff %s' % (
                k, x['own'], '%.3f' % x['zero'] if x['zero'] else '-', x['scaled'],
                ' / '.join('%.2f' % s for s in x['snr']), x['snr_upper'],
                '%.2f' % x['past'] if x['past'] is not None else '- (cutoff past 0.47)'))
    (RES / 'round7').mkdir(exist_ok=True)
    (RES / 'round7' / 'joint-channels.json').write_text(json.dumps(out, indent=1) + '\n')


if __name__ == '__main__':
    main()
