"""Compare decoded product exports with a float ideal (audit-finish-2026-12-08).

python export_cmp.py <dump-dir> <export-dir> <out.json>

Ideal for every export: the dump's dev.f32 (developed_sample, what the HDR export encodes),
BT.709 -> BT.2020, x 203 nits, clipped to 0..1000 nits, PQ-coded, in float.
  hdr-crop: the same 2048 px crop, compared with the decoded 10-bit Y'CbCr (ffmpeg/libdav1d)
            after the rounding floor (the ideal through 10-bit Y'CbCr rounding alone)
  web-*:    ideal resized with PIL Lanczos (support scaled, antialiased) in linear nits per
            channel, then clipped and PQ-coded; product decoded Y' compared per output band;
            overshoot = share of subject pixels where the product leaves the ideal's 3x3
            range by more than 4 of 1023 codes (sharpening halo witness)
"""
import sys, json, pathlib
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
import fa

d, e, outp = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]), sys.argv[3]
meta = json.loads((d / 'meta.json').read_text())
W, H = meta['width'], meta['height']
dev = np.memmap(d / 'dev.f32', dtype=np.float32, mode='r').reshape(H, W, 3)
log = {r['tag']: r for r in json.loads((e / 'exports.json').read_text())}
kr, kb = 0.2627, 0.0593

def to_pq(lin709):
    nits = (lin709 @ fa.M709_2020.T) * 203.0
    return fa.pq_encode(np.clip(nits, 0, 1000))

def ycc(pq):
    Y = kr * pq[..., 0] + (1 - kr - kb) * pq[..., 1] + kb * pq[..., 2]
    cb = (pq[..., 2] - Y) / (2 * (1 - kb)); cr = (pq[..., 0] - Y) / (2 * (1 - kr))
    return Y, cb, cr

def read_yuv(path, w, h):
    a = np.fromfile(path, dtype='<u2')
    assert a.size == 3 * w * h, (a.size, w, h)
    a = a.reshape(3, h, w).astype(np.float32)
    return a[0] / 1023, (a[1] - 512) / 1023, (a[2] - 512) / 1023

res = {}
c = log.get('hdr-crop')
if c and (e / 'hdr-crop.yuv').exists():
    x0, y0, x1, y1 = c['crop_px']
    pq = to_pq(np.asarray(dev[y0:y1, x0:x1], np.float32))
    Y, cb, cr = ycc(pq)
    Yp, cbp, crp = read_yuv(e / 'hdr-crop.yuv', x1 - x0, y1 - y0)
    Yr = np.round(Y * 1023) / 1023
    subj = ndi.uniform_filter(Y, 9) > 0.15
    err = (Yp - Y) * 1023
    res['hdr_crop'] = {
        'crop_px': c['crop_px'], 'report': json.loads(c['report']),
        'luma_err_codes_rms': float(np.sqrt(np.mean(err ** 2))), 'luma_err_codes_max': float(np.abs(err).max()),
        'rounding_floor_rms': float(np.sqrt(np.mean(((Yr - Y) * 1023) ** 2))),
        'psnr_luma_db': float(20 * np.log10(1023 / np.sqrt(np.mean(((Yp - Y) * 1023) ** 2)))),
        'chroma_err_codes_rms': [float(np.sqrt(np.mean(((cbp - cb) * 1023) ** 2))), float(np.sqrt(np.mean(((crp - cr) * 1023) ** 2)))],
        'transfer_subject': [{k: round(v, 5) for k, v in r.items()} for r in fa.transfer(Y, Yp, subj)],
        'transfer_rounding_only': [{k: round(v, 5) for k, v in r.items()} for r in fa.transfer(Y, Yr, subj)],
        'subject_frac': float(subj.mean())}
    print(json.dumps(res['hdr_crop'], indent=1), flush=True)

webs = [t for t in log if t.startswith('web-') and (e / f'{t}.yuv').exists()]
if webs:
    rep = json.loads(log[webs[0]]['report'])
    ow, oh = rep.get('width'), rep.get('height')
    if ow is None:
        raise SystemExit('report lacks size: %s' % log[webs[0]]['report'][:300])
    lin = np.asarray(dev, np.float32) @ fa.M709_2020.T * 203.0
    refs = {}
    for rname, flt in [('lanczos', Image.LANCZOS), ('box', Image.BOX)]:
        ch = [np.asarray(Image.fromarray(np.ascontiguousarray(lin[..., k])).resize((ow, oh), flt), np.float32) for k in range(3)]
        refs[rname] = np.stack(ch, -1)
    del lin
    # Lanczos rings: next to a glint its negative lobe drives all three channels below 0,
    # which the encoder clips to black. Pixels within 3 px of any reference sample outside
    # 0..1000 nits are excluded from the band comparison and counted instead.
    bad = np.any((refs['lanczos'] < 0) | (refs['lanczos'] > 1000), -1)
    bad = ndi.binary_dilation(bad, iterations=3)
    Yr = {k: ycc(fa.pq_encode(np.clip(v, 0, 1000)))[0] for k, v in refs.items()}
    subj = (ndi.uniform_filter(Yr['box'], 5) > 0.15) & ~bad
    res['web_size'] = [ow, oh]
    res['web_excluded_near_clip_frac'] = float(bad.mean())
    lo, hi = ndi.minimum_filter(Yr['box'], 3), ndi.maximum_filter(Yr['box'], 3)
    for t in webs:
        Yp, _, _ = read_yuv(e / f'{t}.yuv', ow, oh)
        over = ((Yp - hi) * 1023 > 4) | ((lo - Yp) * 1023 > 4)
        med = ndi.median_filter(Yp, 3)
        holes = (Yp * 1023 < 40) & (ndi.maximum_filter(Yp, 3) * 1023 > 300) & (med * 1023 > 150)
        res[t] = {f'transfer_vs_{k}': [{kk: round(vv, 4) for kk, vv in r.items()} for r in fa.transfer(Yr[k], Yp, subj, sigmas=[1, 2, 4, 8])] for k in Yr}
        res[t].update({'overshoot_beyond_box_range_frac': float(over[subj].mean()),
                       'black_holes_px': int(holes.sum()),
                       'clipped_samples': json.loads(log[t]['report'])['hdr_metadata']['clipped_samples'],
                       'bytes': json.loads(log[t]['report'])['bytes']})
        print(t, json.dumps(res[t]), flush=True)
    for k in Yr:
        res[f'ref_{k}_box_vs_lanczos'] = [{kk: round(vv, 4) for kk, vv in r.items()} for r in fa.transfer(Yr['lanczos'], Yr['box'], subj, sigmas=[1, 2, 4, 8])] if k == 'box' else None
json.dump(res, open(outp, 'w'), indent=1)
