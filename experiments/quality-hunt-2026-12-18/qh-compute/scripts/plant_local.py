"""Lane qh-compute: the local Wiener prototype on a planted truth (known answer), before any real data.

    python -I plant_local.py

Truth: a texture with a power-law spectrum (f^-1.2 in amplitude^2 ... the records' measured object
exponent is 1.2 in amplitude), its contrast bright on the left and faint on the right, plus a flat strip,
blurred by a diffraction transfer at fc 0.43 x the photosite aperture. Two independent noise draws (shot +
read, the level-dependent model) make two "halves". Arms, each applied identically to both halves:
identity, today's lift as a plain radial filter (a response shaped like the engine's measured one on
E1), stopband only, today + stopband, local lift, local shrink.
Readings per region (bright textured, faint textured, flat): signal amplitude ratio against the target
(truth through today's lift and the optics) by band, from the halves' cross-spectrum; noise power by band
from their difference; and the error against the target.
Pass condition fixed before running: on the bright region the local lift keeps >= 0.97 of today's signal
in 0.15-0.30 and 0.30-0.40; on the faint region it lowers 0.30-0.50 noise power; on flat ground both it and
the stopband lower noise power past the cutoff to under 0.05 of today's.
"""
import json
import sys

import numpy as np

sys.path.insert(0, __file__.rsplit('\\', 1)[0] if '\\' in __file__ else '.')
import qhc  # noqa: E402

rng = np.random.default_rng(7)
N = 1024
FC = 0.43


def mtf(f):
    nu = np.clip(f / FC, 0, 1)
    return (2 / np.pi) * (np.arccos(nu) - nu * np.sqrt(1 - nu * nu)) * np.abs(np.sinc(f))


# today's lift: rises to 2.9 at 0.35-0.37 and falls to 1.0 past the cutoff (E1's measured shape)
cen = [0.0, 0.11, 0.19, 0.25, 0.29, 0.31, 0.33, 0.35, 0.37, 0.39, 0.41, 0.45, 0.5, 0.71]
gn = [1.0, 1.34, 1.60, 1.84, 2.09, 2.30, 2.56, 2.88, 2.90, 2.08, 1.38, 1.03, 1.0, 1.0]
lift = qhc.interp_gain(cen, gn)

f = qhc.freq_grid(N, N)
amp = np.where(f > 0, np.maximum(f, 1.0 / N) ** -0.6, 0)
tex = np.real(np.fft.ifft2(np.fft.fft2(rng.normal(size=(N, N))) * amp))
tex /= tex.std()
col = np.linspace(0, 1, N)[None, :] * np.ones((N, 1))
contrast = np.where(col < 0.4, 0.35, 0.06)  # bright textured, then faint textured
contrast[:, int(0.8 * N):] = 0.0  # flat
level = np.where(col < 0.4, 3000.0, 600.0)  # DN; the faint part is also darker
level[:, int(0.8 * N):] = 300.0
truth = level * (1 + contrast * tex)
blurred = np.real(np.fft.ifft2(np.fft.fft2(truth) * mtf(f)))
target = np.real(np.fft.ifft2(np.fft.fft2(truth) * mtf(f) * lift(f)))
GAIN, READ = 0.404, 1.334  # DN per e-, DN: the records' ISO 100 model
FOLD = 1.0 / 26  # a fold of about 26 frames per half: variance per sample divided by 26


def draw():
    var = (GAIN * np.maximum(blurred, 0) + READ ** 2) * FOLD
    return blurred + rng.normal(size=blurred.shape) * np.sqrt(var)


A, B = draw(), draw()
noise_shape = lambda ff: np.ones_like(ff)  # the plant's noise is white

arms = {}
arms['identity'] = (A, B)
arms['today'] = (qhc.radial_filter(A, lift), qhc.radial_filter(B, lift))
var1 = (GAIN * np.maximum(blurred, 0) + READ ** 2)  # one frame's variance, as the engine's gate reads it
arms['today-gated'] = tuple(qhc.engine_gate(h, qhc.radial_filter(h, lift), var1, lift)[0] for h in (A, B))
sb = qhc.stopband(FC * 0.97, FC * 1.07)
arms['today-gated+stopband'] = tuple(qhc.radial_filter(h, sb) for h in arms['today-gated'])
arms['stopband'] = (qhc.radial_filter(A, sb), qhc.radial_filter(B, sb))
arms['today+stopband'] = (qhc.radial_filter(A, lambda ff: lift(ff) * sb(ff)),
                          qhc.radial_filter(B, lambda ff: lift(ff) * sb(ff)))
M = 0.5 * (A + B)
for mode in ('lift', 'shrink'):
    # designed once on the mean of the halves (as the engine would design on the full stack), frozen, and
    # applied alike to both halves; the base under sigma 3 px gets today's lift globally
    oa, g, lev = qhc.local_restore(A, lift, noise_shape, FC * 1.07, design_on=M, mode=mode, stop_lo=FC * 1.10)
    ob, _, _ = qhc.local_restore(B, lift, noise_shape, FC * 1.07, gains=g)
    arms['local-' + mode] = (oa, ob)

regions = {'bright': (slice(64, N - 64), slice(32, int(0.4 * N) - 32)),
           'faint': (slice(64, N - 64), slice(int(0.4 * N) + 32, int(0.8 * N) - 32)),
           'flat': (slice(64, N - 64), slice(int(0.8 * N) + 16, N - 16))}
bands = [(0.06, 0.15), (0.15, 0.30), (0.30, 0.40), (0.40, 0.50), (0.45, 0.70)]
T = 128
res = {}
for rname, (sy, sx) in regions.items():
    ys = range(sy.start, sy.stop - T + 1, T)
    xs = range(sx.start, sx.stop - T + 1, T)
    for arm, (a, b) in arms.items():
        S = []
        Nn = []
        St = []
        E = []
        for y in ys:
            for x in xs:
                ta, tb = a[y:y + T, x:x + T], b[y:y + T, x:x + T]
                tt = target[y:y + T, x:x + T]
                S.append(qhc.radial_cross(ta, tb))
                Nn.append(qhc.radial_power(ta - tb) / 2)
                St.append(qhc.radial_power(tt))
                E.append(qhc.radial_power(0.5 * (ta + tb) - tt))
        S, Nn, St, E = (np.nanmean(v, axis=0) for v in (S, Nn, St, E))
        res[(rname, arm)] = {('%.2f-%.2f' % bd): {
            'signal_amp_vs_target': float(np.sqrt(max(qhc.band(S, *bd), 0) / qhc.band(St, *bd)))
            if qhc.band(St, *bd) > 0 else None,
            'noise_power': qhc.band(Nn, *bd), 'error_power_vs_target': qhc.band(E, *bd)} for bd in bands}

base = 'today'
print('region arm | band: signal amp vs target / noise power vs today / error power vs today')
out = {}
for (rname, arm), d in res.items():
    line = []
    for bd, v in d.items():
        t = res[(rname, base)][bd]
        sa = v['signal_amp_vs_target']
        line.append('%s %s/%.3f/%.3f' % (bd, 'nan' if sa is None else '%.3f' % sa,
                                        v['noise_power'] / t['noise_power'],
                                        v['error_power_vs_target'] / t['error_power_vs_target']))
    print(rname, arm, ' | '.join(line))
    out['%s/%s' % (rname, arm)] = d
json.dump(out, open(sys.argv[1] if len(sys.argv) > 1 else 'plant-local.json', 'w'), indent=1)
