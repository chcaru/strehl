"""Lanczos 3 Web export: dark rims next to glints, without and with STREHL_LANCZOS_CLAMP=on.

python lanczos_rims.py <out.json> <label> <dump-dir> <export-dir>
References (audit export_cmp.py): the dump's dev.f32 in Rec.2020 nits resized per channel with PIL
BOX (no ringing) and PIL LANCZOS (antialiased), clipped to 0..1000 nits, PQ, luma Y'.
Per arm (decoded yuv444p10le Y'):
  dark_drop_px     pixels more than 150/1023 under the box reference (the audit's rim count)
  holes_px         the audit's black-hole detector (Y' < 40 with a 3x3 max > 300 and median > 150)
  overshoot_frac   subject pixels leaving the box reference's 3x3 range by more than 4/1023
  transfer         gain / nsr per DoG band vs each reference on the subject (fa.transfer), with
                   pixels within 3 px of a reference sample outside 0..1000 nits excluded
Witness: the worst dark drop of the unclamped arm, 64 px around it, all arms, x4 nearest, PQ->sRGB view.
"""
import sys, json, pathlib
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / 'audit-2026-12-08' / 'finish'))
import fa
outp, label, d, e = sys.argv[1], sys.argv[2], pathlib.Path(sys.argv[3]), pathlib.Path(sys.argv[4])
meta = json.loads((d / 'meta.json').read_text()); W, H = meta['width'], meta['height']
log = {r['tag']: r for r in json.loads((e / 'exports.json').read_text())}
kr, kb = 0.2627, 0.0593
rep = json.loads(log['web-mitchell']['report']); ow, oh = rep['width'], rep['height']
dev = np.memmap(d / 'dev.f32', dtype=np.float32, mode='r').reshape(H, W, 3)
refs = {}
for rname, flt in [('box', Image.BOX), ('lanczos', Image.LANCZOS)]:
    ch = []
    for k in range(3):
        plane = np.ascontiguousarray((np.asarray(dev, np.float32) @ fa.M709_2020[k].astype(np.float32)) * 203.0)
        ch.append(np.asarray(Image.fromarray(plane).resize((ow, oh), flt), np.float32))
    refs[rname] = np.stack(ch, -1)
def Yof(lin):
    pq = fa.pq_encode(np.clip(lin, 0, 1000))
    return kr * pq[..., 0] + (1 - kr - kb) * pq[..., 1] + kb * pq[..., 2]
Yr = {k: Yof(v) for k, v in refs.items()}
bad = ndi.binary_dilation(np.any((refs['lanczos'] < 0) | (refs['lanczos'] > 1000), -1), iterations=3)
subj = (ndi.uniform_filter(Yr['box'], 5) > 0.15)
lo, hi = ndi.minimum_filter(Yr['box'], 3), ndi.maximum_filter(Yr['box'], 3)
res = {'label': label, 'web_size': [ow, oh]}
Ys = {}
for t in ['web-mitchell', 'web-lanczos-off', 'web-lanczos-on']:
    a = np.fromfile(e / f'{t}.yuv', '<u2').reshape(3, oh, ow).astype(np.float32)
    Yp = a[0] / 1023; Ys[t] = Yp
    drop = (Yr['box'] - Yp) * 1023 > 150
    holes = (Yp * 1023 < 40) & (ndi.maximum_filter(Yp, 3) * 1023 > 300) & (ndi.median_filter(Yp, 3) * 1023 > 150)
    over = ((Yp - hi) * 1023 > 4) | ((lo - Yp) * 1023 > 4)
    m = subj & ~bad
    res[t] = {'dark_drop_px': int(drop.sum()), 'worst_drop_codes': float(((Yr['box'] - Yp) * 1023).max()),
              'holes_px': int(holes.sum()), 'overshoot_frac': float(over[m].mean()),
              'transfer_vs_box': [{kk: round(vv, 4) for kk, vv in r.items()} for r in fa.transfer(Yr['box'], Yp, m, sigmas=[1, 2, 4, 8])],
              'transfer_vs_lanczos': [{kk: round(vv, 4) for kk, vv in r.items()} for r in fa.transfer(Yr['lanczos'], Yp, m, sigmas=[1, 2, 4, 8])],
              'env': log[t].get('env')}
    print(t, json.dumps(res[t]), flush=True)
dd = (Yr['box'] - Ys['web-lanczos-off']) * 1023
iy, ix = np.unravel_index(np.argmax(dd), dd.shape)
x0, y0 = int(max(0, min(ow - 64, ix - 32))), int(max(0, min(oh - 64, iy - 32)))
res['witness_origin_output_px'] = [x0, y0, 64]
def view(Y):  # PQ code -> nits -> sRGB display of 0..203 nits, 8-bit
    nits = fa.pq_decode(Y) / 203.0
    return (np.clip(fa.srgb_encode(nits), 0, 1) * 255 + 0.5).astype(np.uint8)
tiles = [np.kron(view(Ys[t][y0:y0 + 64, x0:x0 + 64]), np.ones((4, 4), np.uint8)) for t in ['web-mitchell', 'web-lanczos-off', 'web-lanczos-on']]
sep = np.full((256, 4), 255, np.uint8)
Image.fromarray(np.concatenate([tiles[0], sep, tiles[1], sep, tiles[2]], 1)).save(
    f'C:/strehl-scratch/sw/shared/finish/{label}-web-mitchell-lanczos-clamped-x{x0}-y{y0}-x4.png')
p = pathlib.Path(outp); allr = json.loads(p.read_text()) if p.exists() else {}
allr[label] = res; p.write_text(json.dumps(allr, indent=1))
