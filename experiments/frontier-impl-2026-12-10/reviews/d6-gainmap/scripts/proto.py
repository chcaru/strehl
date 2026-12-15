"""Lane d6-gainmap: prototype one Web file carrying Strehl's SDR rendition as its base and Strehl's HDR rendition
through a gain map. Outside the product: the renditions come from candidate 10's command line (develop.py), are
reduced to the owner's Web size the way lane screen-rest emulated the product's reduced export (Mitchell in linear
light, the product's output sharpening: sRGB-coded luminance for SDR, PQ-coded luminance for HDR), and are written
by libavif 1.4.2 (avifenc, avifgainmaputil; BSD-2) and libultrahdr 2.0.2 (ultrahdr_app; Apache-2.0).

  python proto.py web <tag>       reduce dev/<tag>/full.tiff and full-hdr.avif to 2546 px; write the inputs
  python proto.py encode <tag>    write the candidate files and today's files; sizes and rough wall times
  python proto.py check <tag>     decode every file: SDR side against the SDR rendition, HDR side against the HDR
                                  rendition (gain fully applied); controls included

Units. SDR: 8-bit sRGB codes and mean display-linear light. HDR: 10-bit PQ codes (full range, 0..1023) on each
Rec.2020 channel, and nits.
"""
import json
import pathlib
import subprocess
import sys
import time

import imagecodecs
import numpy as np
import tifffile

sys.path.insert(0, 'C:/strehl-scratch/impl/wt/review-screen/experiments/frontier-impl-2026-12-10/screen-rest/scripts')
import webcopy  # noqa: E402  (no side effects at import)

S = pathlib.Path('C:/strehl-scratch/impl/review-d6')
AV = S / 'tools' / 'libavif'
UHDR = S / 'bin' / 'ultrahdr_app.exe'
Y2020 = np.array([0.2627, 0.6780, 0.0593])
Y709 = np.array([0.2126, 0.7152, 0.0722])
R2020_TO_709 = np.array([[1.6605, -0.5876, -0.0728], [-0.1246, 1.1329, -0.0083], [-0.0182, -0.1006, 1.1187]])
WHITE = 203.0     # the recipes' reference white (recipe.hdr.reference_white_nits)


def pq_decode(c):
    e = np.clip(c, 0, 1) ** (32 / 2523)
    return 10000 * (np.maximum(e - 3424 / 4096, 0) / (2413 / 128 - 2392 / 128 * e)) ** (16384 / 2610)


def pq_encode(n):
    l = (np.clip(n, 0, 10000) / 10000) ** (2610 / 16384)
    return ((3424 / 4096 + 2413 / 128 * l) / (1 + 2392 / 128 * l)) ** (2523 / 32)


def reduce_hdr(nits):
    """Lane screen-rest's d6.reduce_hdr, unchanged: Mitchell in linear light, then the product's sharpening on
    PQ-coded luminance (sharpen.rs, Coding::Pq)."""
    import scipy.ndimage as ndi
    h, w, _ = nits.shape
    ow, oh = 2546, int(round(h * 2546 / w))
    ax, ay = webcopy.resample_matrix(w, ow), webcopy.resample_matrix(h, oh)
    out = np.empty((oh, ow, 3), np.float64)
    for c in range(3):
        out[..., c] = ay @ (ax @ nits[..., c].astype(np.float64).T).T
    out = np.maximum(out, 0)
    y = out @ Y2020
    coded = pq_encode(y)
    k = np.exp(-np.arange(-3, 4) ** 2 / (2 * 0.8 ** 2))
    k /= k.sum()
    bl = ndi.convolve1d(ndi.convolve1d(coded, k, axis=1, mode='nearest'), k, axis=0, mode='nearest')
    d = coded - bl
    cored = np.sign(d) * np.maximum(np.abs(d) - 0.016, 0)
    target = pq_decode(coded + 0.5 * cored)
    with np.errstate(divide='ignore', invalid='ignore'):
        g = np.clip(target / y, 0.5, 2.0)
    g = np.where((cored == 0) | ~(y > 1e-6), 1.0, g)
    return out * g[..., None]


def run(cmd, log):
    t0 = time.time()
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True)
    dt = time.time() - t0
    with open(log, 'a', encoding='utf-8') as f:
        f.write(' '.join(str(c) for c in cmd) + f'\nexit {r.returncode} wall {dt:.2f} s\n{r.stdout[-3000:]}{r.stderr[-3000:]}\n\n')
    if r.returncode != 0:
        raise SystemExit(f'failed ({r.returncode}): {cmd}\n{r.stdout[-2000:]}{r.stderr[-2000:]}')
    return dt, r.stdout + r.stderr


def web(tag):
    d = S / 'dev' / tag
    t0 = time.time()
    sdr = webcopy.web(tifffile.imread(str(d / 'full.tiff')))                # 16-bit sRGB, the SDR rendition
    raw = imagecodecs.avif_decode((d / 'full-hdr.avif').read_bytes())
    hdr = reduce_hdr(pq_decode(raw.astype(np.float64) / 1023.0))             # Rec.2020 nits, the HDR rendition
    peak = float(json.loads((d / 'recipe.json').read_text())['hdr']['peak_nits'])
    hdr = np.clip(hdr, 0, peak)
    assert sdr.shape == hdr.shape, (sdr.shape, hdr.shape)
    h, w, _ = sdr.shape
    (d / 'web-sdr16.png').write_bytes(imagecodecs.png_encode(sdr))
    pq16 = np.round(pq_encode(hdr) * 65535).astype(np.uint16)
    (d / 'web-hdr-pq16.png').write_bytes(imagecodecs.png_encode(pq16))
    np.save(d / 'web-hdr-nits.npy', hdr.astype(np.float32))
    # raw inputs for ultrahdr_app: HDR rgba1010102 (PQ, full range), SDR rgba8888 (sRGB)
    c10 = np.round(pq_encode(hdr) * 1023).astype(np.uint32)
    packed = c10[..., 0] | (c10[..., 1] << 10) | (c10[..., 2] << 20) | (np.uint32(3) << 30)
    packed.astype('<u4').tofile(d / 'web-hdr.rgba1010102')
    s8 = np.clip(np.round(sdr / 257.0), 0, 255).astype(np.uint8)
    np.concatenate([s8, np.full((h, w, 1), 255, np.uint8)], -1).tofile(d / 'web-sdr.rgba8888')
    info = {'w': w, 'h': h, 'peak_nits_recipe': peak, 'hdr_max_nits': float(hdr.max()),
            'hdr_p999_lum_nits': float(np.percentile(hdr @ Y2020, 99.9)),
            'headroom_log2_peak_over_white': float(np.log2(max(hdr.max(), WHITE) / WHITE)),
            'wall_s': round(time.time() - t0, 1)}
    (d / 'web-info.json').write_text(json.dumps(info, indent=1))
    print(tag, info, flush=True)


# name -> (kind, arguments). Quality 99 stands in for the owner's preset (Strehl quality 100 = rav1e quantizer 1);
# quality 90 is an ordinary Web quality. Gain maps: 8 bit, full size unless named ds2, three channels unless g1.
def variants(tag):
    d = S / 'dev' / tag
    sdr, hdr = d / 'web-sdr16.png', d / 'web-hdr-pq16.png'
    common = ['-y', '444', '-d', '10', '-s', '6', '-j', 'all']
    # the content light levels Strehl writes (avif.rs: MaxCLL = ceil of the brightest channel, MaxFALL = ceil of the
    # mean luminance); Chromium's tone map reads the content peak from this metadata
    nits = np.load(d / 'web-hdr-nits.npy')
    clli = f'{int(np.ceil(nits.max()))},{int(np.ceil((nits @ Y2020).mean()))}'
    out = {}
    for q in (99, 90):
        out[f'today-hdr-q{q}.avif'] = [AV / 'avifenc.exe', '--cicp', '9/16/9', '-r', 'full', '--clli', clli, '-q', q,
                                       *common, hdr]
        out[f'sdr-q{q}.avif'] = [AV / 'avifenc.exe', '--cicp', '1/13/1', '-r', 'full', '-q', q, *common, sdr]
        out[f'gm-q{q}.avif'] = [AV / 'avifgainmaputil.exe', 'combine', sdr, hdr, None, '--cicp-base', '1/13/1',
                                '--cicp-alternate', '9/16/9', '--clli-alternate', clli, '-q', q, '--qgain-map', q, '--depth-gain-map', '8',
                                '--yuv-gain-map', '444', '--downscaling', '1', *common]
    # the arithmetic alone: lossless base (10 bit) and lossless gain map
    out['gm-lossless.avif'] = out['gm-q99.avif'][:]
    i = out['gm-lossless.avif'].index('-q')
    out['gm-lossless.avif'][i + 1] = 100
    out['gm-lossless.avif'][out['gm-lossless.avif'].index('--qgain-map') + 1] = 100
    out['gm-q90-g1.avif'] = out['gm-q90.avif'][:]
    out['gm-q90-g1.avif'][out['gm-q90-g1.avif'].index('--yuv-gain-map') + 1] = '400'
    out['gm-q90-ds2.avif'] = out['gm-q90.avif'][:]
    out['gm-q90-ds2.avif'][out['gm-q90-ds2.avif'].index('--downscaling') + 1] = '2'
    # control: a "gain map" that carries nothing (the SDR rendition as its own alternate)
    out['control-flat-gm-q90.avif'] = [AV / 'avifgainmaputil.exe', 'combine', sdr, sdr, None, '--cicp-base', '1/13/1',
                                       '--cicp-alternate', '1/13/1', '-q', 90, '--qgain-map', 90, *common]
    info = json.loads((d / 'web-info.json').read_text())
    w, h = info['w'], info['h']
    peak = info['peak_nits_recipe']
    for q in (100, 95, 90):
        out[f'gm-q{q}.jpg'] = [UHDR, '-m', '0', '-p', d / 'web-hdr.rgba1010102', '-y', d / 'web-sdr.rgba8888',
                               '-a', '5', '-b', '3', '-w', w, '-h', h, '-C', '2', '-c', '0', '-t', '2', '-R', '1',
                               '-q', q, '-Q', q, '-s', '1', '-M', '1', '-D', '1', '-L', int(peak), '-z', None]
    return out


def encode(tag):
    d = S / 'dev' / tag
    o = d / 'out'
    o.mkdir(exist_ok=True)
    log = o / 'encode.log'
    res = {}
    for name, cmd in variants(tag).items():
        if name.endswith('.jpg') and not UHDR.exists():   # review: libultrahdr not rebuilt
            continue
        target = o / name
        if target.exists():
            target.unlink()
        cmd = [target if c is None else c for c in cmd]
        if cmd[0] == AV / 'avifenc.exe':
            cmd = cmd + [target]
        dt, _ = run(cmd, log)
        res[name] = {'bytes': target.stat().st_size, 'wall_s': round(dt, 2)}
        print(tag, name, res[name], flush=True)
    # Strehl's own SDR JPEG path is image::JpegEncoder quality 90; Pillow stands in for the size only
    from PIL import Image
    s8 = np.fromfile(d / 'web-sdr.rgba8888', np.uint8).reshape(-1, json.loads((d / 'web-info.json').read_text())['w'], 4)[..., :3]
    Image.fromarray(s8).save(o / 'sdr-q90.jpg', quality=90)
    res['sdr-q90.jpg'] = {'bytes': (o / 'sdr-q90.jpg').stat().st_size, 'wall_s': None}
    (o / 'sizes.json').write_text(json.dumps(res, indent=1))


def oklab(lin709):
    m1 = np.array([[0.4122214708, 0.5363325363, 0.0514459929], [0.2119034982, 0.6806995451, 0.1073969566],
                   [0.0883024619, 0.2817188376, 0.6299787005]])
    m2 = np.array([[0.2104542553, 0.7936177850, -0.0040720468], [1.9779984951, -2.4285922050, 0.4505937099],
                   [0.0259040371, 0.7827717662, -0.8086757660]])
    lms = np.cbrt(np.maximum(lin709 @ m1.T, 0))
    return lms @ m2.T


def sdr_compare(got8, ref16):
    """got: 8-bit sRGB (H, W, 3); ref: the 16-bit SDR rendition."""
    ref8 = np.round(ref16.astype(np.float64) / 257.0)
    g = got8.astype(np.float64)
    diff = np.abs(g - ref8)
    lg, lr = webcopy.srgb_decode(g / 255.0), webcopy.srgb_decode(ref8 / 255.0)
    de = np.linalg.norm(oklab(lg) - oklab(lr), axis=-1) * 100
    lit = (lr @ Y709) > 0.002
    return {'max_abs_codes': float(diff.max()), 'mean_abs_codes': float(diff.mean()),
            'p999_abs_codes': float(np.percentile(diff.max(-1), 99.9)),
            'light_ratio': float((lg @ Y709).mean() / (lr @ Y709).mean()),
            'deltaE_ok_x100_mean_lit': float(de[lit].mean()), 'deltaE_ok_x100_p99_lit': float(np.percentile(de[lit], 99))}


def hdr_compare(got_nits, ref_nits, gm_mask=None):
    """Both Rec.2020 nits (H, W, 3). PQ code error in 10-bit units, over all pixels and over the pixels where the HDR
    rendition is brighter than the SDR one by more than 1 % (the gain map's support)."""
    e = (pq_encode(got_nits) - pq_encode(ref_nits)) * 1023
    r = {'pq10_rms_all': float(np.sqrt((e ** 2).mean())), 'pq10_p999_abs': float(np.percentile(np.abs(e), 99.9)),
         'pq10_max_abs': float(np.abs(e).max()),
         'lum_ratio_got_over_ref': float((got_nits @ Y2020).mean() / (ref_nits @ Y2020).mean()),
         'peak_got_nits': float(got_nits.max()), 'peak_ref_nits': float(ref_nits.max())}
    vis = (ref_nits @ Y2020) > 1.0
    r['pq10_rms_lum_gt_1nit'] = float(np.sqrt((e[vis] ** 2).mean()))
    above = (ref_nits @ Y2020) > WHITE
    if above.any():
        r['share_above_white'] = float(above.mean())
        r['pq10_rms_above_white'] = float(np.sqrt((e[above] ** 2).mean()))
        r['lum_ratio_above_white'] = float((got_nits @ Y2020)[above].mean() / (ref_nits @ Y2020)[above].mean())
    if gm_mask is not None and gm_mask.any():
        r['pq10_rms_on_map'] = float(np.sqrt((e[gm_mask] ** 2).mean()))
        r['share_on_map'] = float(gm_mask.mean())
        top = (ref_nits @ Y2020) > np.percentile(ref_nits @ Y2020, 99.9)
        r['lum_ratio_brightest_0.1pct'] = float((got_nits @ Y2020)[top].mean() / (ref_nits @ Y2020)[top].mean())
    return r


def alt_headroom(txt):
    for line in txt.splitlines():
        if 'alternate headroom' in line.lower():
            try:
                return float(line.split(':', 1)[1].strip().split()[0])
            except ValueError:
                return None
    return None


def read_png(p):
    return imagecodecs.png_decode(pathlib.Path(p).read_bytes())


def check(tag):
    d = S / 'dev' / tag
    o = d / 'out'
    log = o / 'check.log'
    ref16 = read_png(d / 'web-sdr16.png')
    refh = np.load(d / 'web-hdr-nits.npy').astype(np.float64)
    h, w, _ = ref16.shape
    sdr_lin2020 = np.einsum('ij,...j->...i', np.linalg.inv(R2020_TO_709),
                            webcopy.srgb_decode(ref16 / 65535.0)) * WHITE
    on_map = (refh @ Y2020) > 1.01 * (sdr_lin2020 @ Y2020) + 0.05
    res = {'share_hdr_brighter_than_sdr_1pct': float(on_map.mean())}
    dec = o / 'dec'
    dec.mkdir(exist_ok=True)
    meta = {}
    for name in sorted(p.name for p in o.iterdir() if p.suffix in ('.avif', '.jpg')):
        f = o / name
        r = {}
        # SDR side: what a viewer that ignores the map, or a gain-map viewer at headroom 0, shows
        if name.endswith('.avif'):
            base = imagecodecs.avif_decode(f.read_bytes())       # the primary item (libavif)
            if base.dtype != np.uint8:
                base = np.round(base.astype(np.float64) * 255 / 1023)
            if name.startswith('today-hdr'):
                r['primary_is_hdr'] = True
            else:
                r['sdr_primary_vs_rendition'] = sdr_compare(base, ref16)
        else:
            from PIL import Image
            import io
            base = np.asarray(Image.open(io.BytesIO(f.read_bytes())).convert('RGB'))
            r['sdr_primary_vs_rendition'] = sdr_compare(base, ref16)
        if name.startswith('gm') or name.startswith('control'):
            if name.endswith('.avif'):
                _, txt = run([AV / 'avifgainmaputil.exe', 'printmetadata', f], log)
                meta[name] = txt
                head = None
                head = alt_headroom(txt)
                hd = head if head else 2.3
                # libavif applies the map: headroom 0 (an SDR display) and the alternate's headroom (full HDR)
                for hr, tagname in ((0, 'h0'), (hd, 'hfull')):
                    tgt = dec / f'{name}.{tagname}.png'
                    cicp = '1/13/1' if hr == 0 else '9/16/9'
                    run([AV / 'avifgainmaputil.exe', 'tonemap', f, tgt, '--headroom', hr, '--cicp-output', cicp,
                         '-d', '8' if hr == 0 else '10'], log)
                    a = read_png(tgt)
                    if hr == 0:
                        a8 = a if a.dtype == np.uint8 else np.round(a / 257.0)
                        r['libavif_tonemap_h0_vs_sdr_rendition'] = sdr_compare(a8[..., :3], ref16)
                    else:
                        nits = pq_decode(a[..., :3].astype(np.float64) / (65535.0 if a.dtype == np.uint16 else 255.0))
                        r['libavif_tonemap_full_vs_hdr_rendition'] = hdr_compare(nits, refh, on_map)
                        r['libavif_alternate_headroom'] = hd
            else:
                # libultrahdr decodes its own file: PQ rgba1010102 at the full boost
                tgt = dec / f'{name}.pq.raw'
                run([UHDR, '-m', '1', '-j', f, '-o', '2', '-O', '5', '-z', tgt], log)
                p = np.fromfile(tgt, '<u4')[: h * w].reshape(h, w)
                c = np.stack([(p >> (10 * i)) & 1023 for i in range(3)], -1).astype(np.float64)
                nits = pq_decode(c / 1023)
                # libultrahdr writes the decoded HDR in the base's gamut (BT.709) when the map was made in the base
                # colour space: per-channel ratios 1.007/1.009/1.002 read as BT.709 against 1.089/0.995/0.859 read as
                # Rec.2020 (dbg3.py, harlequin). So read as BT.709 and convert to Rec.2020 for the comparison.
                as709 = np.einsum('ij,...j->...i', np.linalg.inv(R2020_TO_709), nits)
                r['libultrahdr_pq_vs_hdr_rendition'] = hdr_compare(as709, refh, on_map)
                r['libultrahdr_pq_read_as_rec2020_vs_hdr_rendition'] = hdr_compare(nits, refh, on_map)
                _, txt = run([UHDR, '-m', '1', '-j', f, '-P'], log)
                meta[name] = txt
        if name.startswith('today-hdr'):
            full = imagecodecs.avif_decode(f.read_bytes()).astype(np.float64) / 1023.0
            r['decode_vs_hdr_rendition'] = hdr_compare(pq_decode(full), refh, on_map)
        res[name] = r
        print(tag, name, json.dumps(r)[:600], flush=True)
    (o / 'check.json').write_text(json.dumps(res, indent=1))
    (o / 'metadata.txt').write_text('\n\n'.join(f'== {k}\n{v}' for k, v in meta.items()))


if __name__ == '__main__':
    {'web': web, 'encode': encode, 'check': check}[sys.argv[1]](sys.argv[2])
