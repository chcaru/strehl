"""R4 (qh-capture): noise at the close-up's darkest body tones, 8 s ISO 100 against 2 s ISO 400 and
2 s ISO 100, from the interleaved set `E-R4` of rig night 11.

Single-frame noise, free of motion between frames: on smooth tiles the two green sites of a 2 x 2 quad
see nearly the same light, so (G1 - G2) / sqrt(2), less its tile mean, is the photosite noise. Tiles are
chosen once, on the first 8 s frame: inside the subject (level over 8 times the ground's), smooth (the
3-px-smoothed green varies by under 3 % rms inside the tile, so texture adds little to G1 - G2), and in
the lowest quarter of the subject's tile levels (the darkest body tones). The same tiles are read in
every frame. Per arm: the tile's level and noise in electrons (gain 0.400 DN/e at ISO 100, 1.60 at ISO
400, from the frontier's measured 0.400 at 100 and 1.287 at 320 by the ratio of ISO), the signal-to-noise
ratio, and the ratio of the measured variance to the photon-and-read model (3.3 e- at ISO 100, 1.4 e- at
ISO 400). Control: the model ratio must read near 1 in every arm; texture leaking into G1 - G2 would
push it over 1 alike in all arms (it scales with the signal, not with the photons).

Usage: python -I noise_r4.py <archive_tool> <scratch_dir> <out.txt> <run A1> <run B1> <run C1> <run A2> ...
(runs in capture order A B C A B C ...; arms read from the order)
"""
import subprocess
import sys
from pathlib import Path

import numpy as np
import rawpy
from scipy import ndimage as ndi

tool, scratch, out = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
runs = [Path(p) for p in sys.argv[4:]]
scratch.mkdir(parents=True, exist_ok=True)
ARMS = [("A 8 s ISO 100", 8.0, 100, 0.400, 3.3), ("B 2 s ISO 400", 2.0, 400, 1.600, 1.4),
        ("C 2 s ISO 100", 2.0, 100, 0.400, 3.3)]
T = 32


def greens(path):
    with rawpy.imread(str(path)) as im:
        a = im.raw_image_visible.astype(np.float32).copy()
        pat = im.raw_pattern.copy()
        black = np.array(im.black_level_per_channel, dtype=np.float32)
    ys, xs = np.where(pat == 1)
    ys3, xs3 = np.where(pat == 3)
    g1 = a[ys[0]::2, xs[0]::2] - black[1]
    g2 = a[ys3[0]::2, xs3[0]::2] - black[3]
    h, w = min(g1.shape[0], g2.shape[0]), min(g1.shape[1], g2.shape[1])
    return g1[:h, :w], g2[:h, :w]


def tiles(x):
    h, w = x.shape[0] // T, x.shape[1] // T
    return x[: h * T, : w * T].reshape(h, T, w, T)


def restore(f):
    subprocess.run([tool, "restore", str(f), "--output-dir", str(scratch)], capture_output=True, text=True, check=True)
    return scratch / f.name[: -len(".straw")]


sel = None
res = {a[0]: [] for a in ARMS}
lines = []
for i, run in enumerate(runs):
    arm = ARMS[i % 3]
    for f in sorted(run.glob("frame-*.ARW.straw")):
        p = restore(f)
        g1, g2 = greens(p)
        p.unlink()
        m = tiles(0.5 * (g1 + g2)).mean(axis=(1, 3))
        if sel is None:
            sm = ndi.gaussian_filter(g1, 3.0)
            tsm = tiles(sm)
            rough = tsm.std(axis=(1, 3)) / np.maximum(tsm.mean(axis=(1, 3)), 1e-3)
            ground = np.percentile(m, 5)
            subj = m > 8 * max(ground, 1.0)
            dark = m <= np.percentile(m[subj], 25)
            sel = subj & dark & (rough < 0.03)
            lines.append(f"tiles chosen on {f.parent.name}/{f.name}: {int(sel.sum())} of {sel.size} "
                         f"(subject {int(subj.sum())}, ground p5 {ground:.1f} DN)")
            scale_sel = m[sel].mean()
        d = (g1 - g2) / np.sqrt(2.0)
        td = tiles(d)
        var = td.var(axis=(1, 3))
        res[arm[0]].append((m[sel], var[sel]))
for name, t, iso, gain, rn in ARMS:
    lv = np.concatenate([x[0] for x in res[name]])
    vv = np.concatenate([x[1] for x in res[name]])
    e = lv / gain
    sig_e = np.sqrt(vv) / gain
    model = e + rn ** 2
    snr = e / sig_e
    lines.append(f"{name}: frames {len(res[name])}; tile level median {np.median(lv):.1f} DN = {np.median(e):.0f} e-; "
                 f"noise median {np.median(sig_e):.1f} e-; SNR median {np.median(snr):.2f} (p10 {np.percentile(snr, 10):.2f}); "
                 f"measured / model variance median {np.median(sig_e ** 2 / model):.3f}")
snr = {}
for name, *_ in ARMS:
    lv = np.concatenate([x[0] for x in res[name]]); vv = np.concatenate([x[1] for x in res[name]])
    snr[name] = np.median(lv / np.sqrt(vv))
lines.append(f"SNR ratio A / B {snr['A 8 s ISO 100'] / snr['B 2 s ISO 400']:.2f}, A / C {snr['A 8 s ISO 100'] / snr['C 2 s ISO 100']:.2f}, "
             f"B / C {snr['B 2 s ISO 400'] / snr['C 2 s ISO 100']:.3f} (photon model: 2.00, 2.0x, about 1.01)")
Path(out).write_text("\n".join(lines) + "\n", encoding="utf-8")
print("\n".join(lines))
