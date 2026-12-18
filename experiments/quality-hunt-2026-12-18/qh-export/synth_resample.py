"""Q1: the export resize on the synthetic chart (qh-export-probe `synth`).

    python synth_resample.py <native-dir> <out-root> <arm>=<dir> ...

<native-dir> holds the full-size renditions (no resize, no sharpening);
each arm dir holds the 2546 px renditions written through the real export
path. Python arms (linear light, from the native HDR rendition) are added:
py-lanczos3, py-catrom, py-mitchell (a check that this port matches
resample.rs), and gamma-space arms (resizing PQ codes, as the site's HDR step
does; resizing sRGB codes, as a browser does). All measured on the HDR
rendition (nits, Rec.2020), normalised by the plateau levels.

Prints a JSON table: slanted-edge MTF (bright square's left edge) at 0.1 to
0.5 cy/px, ESF overshoot and undershoot, zone-plate residual modulation past
the output Nyquist (aliasing) and passband contrast, glint ring minimum
against the body, 1 px hair peak.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from qhx import pq_decode, pq_encode, read_f32, resize, srgb_decode, srgb_encode  # noqa: E402

W, H = 9504, 6336
OW, OH = 2546, 1697
RX, RY = W / OW, H / OH


def lum(img):
    return img @ np.array([0.2627, 0.6780, 0.0593])


def mtf_slanted(y):
    """Left edge of the bright square at (5000, 1600), rotated 5 degrees."""
    s, c = np.sin(np.radians(5)), np.cos(np.radians(5))
    # Output ROI: around the left edge's middle (source x ~ 4400, y 1300..1900).
    y0, y1 = int(1300 / RY), int(1900 / RY)
    x0, x1 = int(4330 / RX), int(4480 / RX)
    ys, xs = np.mgrid[y0:y1, x0:x1]
    X, Y = (xs + 0.5) * RX, (ys + 0.5) * RY
    u = (X - 5000) * c + (Y - 1600) * s
    d = (u + 600) / RX  # output px, positive inside
    v = y[y0:y1, x0:x1]
    bins = np.round(d * 4) / 4
    keys = np.unique(bins)
    esf = np.array([v[bins == k].mean() for k in keys])
    lo, hi = esf[keys < -6].mean(), esf[keys > 6].mean()
    e = (esf - lo) / (hi - lo)
    over = float(e.max() - 1)
    under = float(-e.min())
    lsf = np.gradient(e, keys)
    sel = (keys > -8) & (keys < 8)
    lsf = lsf[sel] * np.hanning(sel.sum())
    spec = np.abs(np.fft.rfft(lsf, n=1024))
    f = np.fft.rfftfreq(1024, d=0.25)
    spec /= spec[0]
    mtf = {f"{q:.2f}": float(np.interp(q, f, spec)) for q in (0.1, 0.2, 0.25, 0.3, 0.4, 0.5)}
    return mtf, over, under


def zone(y, scale_out=True):
    """Zone plate at (2000, 2000), source radius 1700: f_src = r / 3400 cy/px.
    Output Nyquist (0.5 cy/out px) is f_src = 0.5 / RX at r_nyq = 1700 / RX.
    Residual modulation beyond 1.15 r_nyq (should be flat) against the
    passband modulation at 0.5 r_nyq (should be 0.15 around 0.17)."""
    ys, xs = np.mgrid[0:OH, 0:OW]
    X, Y = (xs + 0.5) * RX, (ys + 0.5) * RY
    r = np.hypot(X - 2000, Y - 2000)
    r_nyq = 1700 / RX
    ring = lambda a, b: (r > a) & (r < b)  # noqa: E731
    out = {}
    alias = y[ring(1.15 * r_nyq, 0.95 * 1700)]
    out["alias_rms_rel"] = float(alias.std() / alias.mean())
    for frac in (0.3, 0.6, 0.8, 0.95):
        band = ring(frac * r_nyq - 4, frac * r_nyq + 4)
        vals = y[band]
        out[f"pass_mod_{frac}"] = float((np.percentile(vals, 98) - np.percentile(vals, 2)) / (2 * vals.mean()))
    return out


def glints(y):
    # Glints at source (600 + 64 k + 32 + 0.5, 4200 + 64 j + 32 + 0.5) on a 0.05 body.
    body = np.median(y[int(4210 / RY):int(4225 / RY), int(700 / RX):int(3700 / RX)])
    mins, peaks = [], []
    for k in range(5, 45):
        gx, gy = (600 + 64 * k + 32.5) / RX, (4200 + 64 * 1 + 32.5) / RY
        xi, yi = int(gx), int(gy)
        win = y[yi - 4:yi + 5, xi - 4:xi + 5]
        mins.append(win.min())
        peaks.append(win.max())
    return {"ring_min_rel_body": float(np.median(mins) / body), "peak_rel_body": float(np.median(peaks) / body)}


def hair(y):
    # 1 px hair at 3 degrees through source (4400, 3650); sample rows y 3500..3800.
    res = {}
    for i, name in ((0, "hair1.0"), (2, "hair2.5")):
        x0 = 4400 + 800 * i
        peaks = []
        for yy in range(int(3500 / RY), int(3800 / RY)):
            Y = (yy + 0.5) * RY
            xc = (x0 + (Y - 3650) * np.tan(np.radians(3))) / RX
            seg = y[yy, int(xc) - 3:int(xc) + 4]
            peaks.append(seg.max())
        res[name] = float(np.median(peaks))
    return res


def measure(y):
    mtf, over, under = mtf_slanted(y)
    r = {"mtf": mtf, "edge_overshoot": over, "edge_undershoot": under}
    r.update(zone(y))
    r.update(glints(y))
    r.update(hair(y))
    return r


def main():
    native = Path(sys.argv[1])
    out_root = Path(sys.argv[2])
    arms = dict(a.split("=", 1) for a in sys.argv[3:])
    table = {}
    for name, d in arms.items():
        hdr = np.asarray(read_f32(Path(d) / "hdr.f32", OW, OH))
        table[name] = measure(lum(hdr))
    nat = np.asarray(read_f32(native / "hdr.f32", W, H))
    y_nat = lum(nat).astype(np.float32)[..., None]
    del nat
    for k in ("mitchell", "lanczos3", "catrom"):
        table[f"py-{k}-linear"] = measure(resize(y_nat, (OW, OH), k)[..., 0])
    # PQ-coded resize (the site's HDR sizes: ffmpeg lanczos on decoded PQ).
    pq = pq_encode(y_nat).astype(np.float32)
    table["py-lanczos3-pq-coded"] = measure(pq_decode(resize(pq, (OW, OH), "lanczos3")[..., 0]))
    # sRGB-coded resize of the SDR view (white 203 nits), as a browser scales.
    s = srgb_encode(y_nat / 203.0).astype(np.float32)
    table["py-lanczos3-srgb-coded"] = measure(srgb_decode(resize(s, (OW, OH), "lanczos3")[..., 0]) * 203.0)
    out_root.mkdir(parents=True, exist_ok=True)
    (out_root / "synth-resample.json").write_text(json.dumps(table, indent=1))
    print(json.dumps(table, indent=1))


if __name__ == "__main__":
    main()
