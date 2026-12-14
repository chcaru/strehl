"""D6 screen (lane screen-rest, follow-up of 2026-12-14): the owner's Web export (HDR AVIF, PQ, Rec.2020,
2546 px, sharpening 0.5 / 0.8 / 0.016) as a viewer with an SDR screen shows it, against the same edits exported
as SDR.

  python d6.py make <tag>          develop SDR (16-bit TIFF) and HDR (PQ AVIF) at full size with the owner's
                                   recipe (candidate 10's CLI), reduce both to 2546 px the product's way
  python d6.py real <tag> <avif>   use an existing Web AVIF of the owner (read only) as the HDR side
  python d6.py crops <tag>         the four regions, every arm, native Web pixels, one sRGB encode

The SDR-screen arms (a browser path cannot be reproduced here; these bracket it):
  A  reference white: 203 nits -> SDR white, every channel clipped at white. The mapping Chromium uses where it
     does no tone mapping (commit 4ec54d51: "A PQ signal of 0.581 maps to 203 nits ... this maps to SDR white").
  B  reference white with a highlight roll-off: the BT.2390 EETF on the PQ code of max(R, G, B), source peak the
     recipe's 1000 nits, target 203 nits, the pixel scaled by the ratio. A stand-in for a browser's tone mapper
     (Chrome's exact curve is not reproduced: UNVERIFIED).
  C  Firefox as of bug 1793091 (open, December 2026): qcms takes PQ 1.0 = 10 000 nits as full output, so 203
     nits lands near 0.02 of white.
"""
import json
import pathlib
import subprocess
import sys

import imagecodecs
import numpy as np
import tifffile

import sr
import webcopy

SCR = sr.SCR
CLI = SCR / 'bin' / 'strehl-cli.exe'
PICS = dict(sr.PICS, gg='strehl-1794242079224-12992-0')
R2020_TO_709 = np.array([[1.6605, -0.5876, -0.0728], [-0.1246, 1.1329, -0.0083], [-0.0182, -0.1006, 1.1187]])
Y2020 = np.array([0.2627, 0.6780, 0.0593])


def pq_decode(c):
    e = np.clip(c, 0, 1) ** (32 / 2523)
    return 10000 * (np.maximum(e - 3424 / 4096, 0) / (2413 / 128 - 2392 / 128 * e)) ** (16384 / 2610)


def pq_encode(n):
    l = (np.clip(n, 0, 10000) / 10000) ** (2610 / 16384)
    return ((3424 / 4096 + 2413 / 128 * l) / (1 + 2392 / 128 * l)) ** (2523 / 32)


def read_avif(path):
    a = imagecodecs.avif_decode(pathlib.Path(path).read_bytes())
    return pq_decode(a.astype(np.float64) / 1023.0).astype(np.float32)   # Rec.2020 linear nits


def reduce_hdr(nits):
    h, w, _ = nits.shape
    ow, oh = 2546, int(round(h * 2546 / w))
    ax, ay = webcopy.resample_matrix(w, ow), webcopy.resample_matrix(h, oh)
    out = np.empty((oh, ow, 3), np.float64)
    for c in range(3):
        out[..., c] = ay @ (ax @ nits[..., c].astype(np.float64).T).T
    out = np.maximum(out, 0)
    # the product's sharpening with PQ coding on luminance (sharpen.rs, Coding::Pq)
    y = out @ Y2020
    coded = pq_encode(y)
    import scipy.ndimage as ndi
    k = np.exp(-np.arange(-3, 4) ** 2 / (2 * 0.8 ** 2)); k /= k.sum()
    bl = ndi.convolve1d(ndi.convolve1d(coded, k, axis=1, mode='nearest'), k, axis=0, mode='nearest')
    d = coded - bl
    cored = np.sign(d) * np.maximum(np.abs(d) - 0.016, 0)
    target = pq_decode(coded + 0.5 * cored)
    with np.errstate(divide='ignore', invalid='ignore'):
        g = np.clip(target / y, 0.5, 2.0)
    g = np.where((cored == 0) | ~(y > 1e-6), 1.0, g)
    return out * g[..., None]


def eetf(n, src_peak=1000.0, dst_peak=203.0):
    """BT.2390 EETF on normalised PQ (min 0), applied to max(R, G, B); returns the scale for each pixel."""
    m = np.max(n, axis=-1)
    e1 = pq_encode(m) / pq_encode(src_peak)
    maxl = pq_encode(dst_peak) / pq_encode(src_peak)
    ks = 1.5 * maxl - 0.5
    t = (e1 - ks) / (1 - ks)
    p = (2 * t ** 3 - 3 * t ** 2 + 1) * ks + (t ** 3 - 2 * t ** 2 + t) * (1 - ks) + (-2 * t ** 3 + 3 * t ** 2) * maxl
    e2 = np.where(e1 < ks, e1, p)
    e2 = np.minimum(e2, maxl)
    out = pq_decode(e2 * pq_encode(src_peak))
    with np.errstate(divide='ignore', invalid='ignore'):
        s = np.where(m > 0, out / m, 1.0)
    return s


def arms(nits2020):
    lin709 = np.einsum('ij,...j->...i', R2020_TO_709, nits2020)
    a = np.clip(lin709 / 203.0, 0, 1)
    b = np.clip(lin709 * eetf(np.maximum(lin709, 0))[..., None] / 203.0, 0, 1)
    c = np.clip(lin709 / 10000.0, 0, 1)
    enc = lambda x: np.round(webcopy.srgb_encode(x) * 65535).astype(np.uint16)
    return {'A-clip203': enc(a), 'B-rolloff': enc(b), 'C-firefox': enc(c)}


def make(tag):
    d = SCR / 'dev' / tag
    d.mkdir(parents=True, exist_ok=True)
    src = sr.LIB / PICS[tag]
    rec = d / 'recipe.json'
    rec.write_bytes((src / 'result.strehl-edits.json').read_bytes())
    for out, extra in (('full.tiff', []), ('full-hdr.avif', ['--hdr', '--quality', '100', '--speed', '10'])):
        if (d / out).exists():
            continue
        cmd = [str(CLI), 'develop', '--recipe', str(rec), '--out', str(d / out)] + extra + [str(src / 'master.tiff')]
        r = subprocess.run(cmd, capture_output=True, text=True)
        (d / f'{out}.log').write_text(' '.join(cmd) + f'\nexit {r.returncode}\n{r.stdout}{r.stderr}')
        print(tag, out, 'exit', r.returncode, flush=True)
        if r.returncode:
            sys.exit(1)
    if not (d / 'web.tiff').exists():
        tifffile.imwrite(str(d / 'web.tiff'), webcopy.web(tifffile.imread(str(d / 'full.tiff'))))
    w = reduce_hdr(read_avif(d / 'full-hdr.avif'))
    np.save(d / 'web-hdr-nits.npy', w.astype(np.float32))


def real(tag, avif):
    d = SCR / 'dev' / tag
    make_sdr_only(tag)
    np.save(d / 'web-hdr-nits.npy', read_avif(avif))


def make_sdr_only(tag):
    d = SCR / 'dev' / tag
    d.mkdir(parents=True, exist_ok=True)
    src = sr.LIB / PICS[tag]
    rec = d / 'recipe.json'
    rec.write_bytes((src / 'result.strehl-edits.json').read_bytes())
    if not (d / 'full.tiff').exists():
        cmd = [str(CLI), 'develop', '--recipe', str(rec), '--out', str(d / 'full.tiff'), str(src / 'master.tiff')]
        r = subprocess.run(cmd, capture_output=True, text=True)
        print(tag, 'sdr exit', r.returncode, flush=True)
    if not (d / 'web.tiff').exists():
        full = tifffile.imread(str(d / 'full.tiff'))
        h, w, _ = full.shape
        global_long = 2546
        tifffile.imwrite(str(d / 'web.tiff'), webcopy.web(full))


def crops(tag):
    d = SCR / 'dev' / tag
    sdr = tifffile.imread(str(d / 'web.tiff'))
    hdr = np.load(d / 'web-hdr-nits.npy')
    if hdr.shape[:2] != sdr.shape[:2]:
        sys.exit(f'shape {hdr.shape} against {sdr.shape}')
    A = arms(hdr)
    s8 = sdr.astype(np.float64) / 257
    y = sr.luma(sdr)
    H, W = y.shape
    S = 300
    lit = s8.max(-1) > 4
    cands = []
    for yy in range(0, H - S, 50):
        for xx in range(0, W - S, 50):
            t = (slice(yy, yy + S), slice(xx, xx + S))
            cands.append((xx, yy, float((s8[t].max(-1) > 245).mean()), float(lit[t].mean()),
                          float(np.median(y[t][lit[t]])) if lit[t].any() else 1.0,
                          float((s8[t].max(-1) - s8[t].min(-1)).mean())))
    pick = {
        'highlights': max(cands, key=lambda c: c[2]),
        'colour': max(cands, key=lambda c: c[5]),
        'shadows': min((c for c in cands if c[3] > 0.9), key=lambda c: c[4]),
        'ground': max((c for c in cands if 0.2 < c[3] < 0.5), key=lambda c: c[2] + c[5] / 255),
    }
    res = {'tag': tag, 'regions': {}}
    for name, c in pick.items():
        x, y0 = c[0], c[1]
        parts = [sdr[y0:y0 + S, x:x + S]] + [A[k][y0:y0 + S, x:x + S] for k in A]
        p = sr.panel(f'd6-{tag}-web-{name}-x{x}-y{y0}-s{S}-sdr-vs-A-B-C', parts, ['SDR export'] + list(A))
        row = {'x': x, 'y': y0, 'panel': str(p)}
        ref = sr.luma(parts[0])
        for k in A:
            t = sr.luma(A[k][y0:y0 + S, x:x + S])
            m = ref > 1e-4
            row[k] = {'mean_light_vs_sdr': float(t[m].mean() / ref[m].mean()) if m.any() else None,
                      'share_at_white': float((A[k][y0:y0 + S, x:x + S].max(-1) >= 65000).mean())}
        row['sdr_share_at_white'] = float((parts[0].max(-1) >= 65000).mean())
        g = parts[0].max(-1) == 0
        row['ground_px'] = int(g.sum())
        row['ground_max_code_in_arms'] = {k: int(A[k][y0:y0 + S, x:x + S][g].max() // 257) if g.any() else None for k in A}
        res['regions'][name] = row
    full = {}
    ref = sr.luma(sdr)
    m = ref > 1e-4
    for k in A:
        t = sr.luma(A[k])
        full[k] = {'mean_light_vs_sdr': float(t[m].mean() / ref[m].mean()),
                   'share_at_white': float((A[k].max(-1) >= 65000).mean()), 'sdr_share_at_white': float((sdr.max(-1) >= 65000).mean())}
    res['whole'] = full
    res['hdr_max_nits'] = float(hdr.max())
    res['hdr_p999_nits'] = float(np.percentile(hdr @ Y2020, 99.9))
    print(json.dumps(res, indent=1))
    (SCR / 'results' / f'd6-{tag}.json').write_text(json.dumps(res, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'make':
        make(sys.argv[2])
    elif sys.argv[1] == 'real':
        real(sys.argv[2], sys.argv[3])
    else:
        crops(sys.argv[2])
