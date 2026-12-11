"""Lane d1: compare one output of the baseline build with the same output of the fixed build, against the master.

  python compare.py <label> <master.tiff> <base> <fix> [keyed=<keyed.u8>] [ground=<key-on base.tiff>]

<base>, <fix>: a 16-bit RGB TIFF (the engine photograph, the desktop's SDR export), a harness `hdr-keyon.f32`
(the desktop's HDR export before PQ coding, nits) or a harness `sdr-identity-keyoff.f32` (sRGB-coded display
values before quantisation; black when every channel's 16-bit code would be 128 or less). Prints one JSON line.

Definitions (holes as census.md 3.2 / census/holes.py): `bright` = the master's largest channel above 5 % of the
tone white (the master description's "white"); a TIFF pixel is black when its three 8-bit codes, (v + 128) // 257,
are 0; an HDR pixel is black when its three values are exactly 0. A hole is a bright black pixel.
`in_gamut` = the master pixel has no negative channel (min >= 0). Counted on whole pictures:
- holes, and holes split by the master's luminance sign / negative channel / in gamut;
- bright pixels of non-positive luminance (the converse: every one of them is a hole on the baseline);
- changed pixels (any channel's value differs), split into in gamut (must be 0) and with a negative channel;
- keyed=: changed pixels where the staged sample is exactly zero (membership 1; must be 0), the exact-zero
  (16-bit or exact float) count over those pixels, before and after, and the holes that lie inside them (a
  bright pixel the key blackens fully is black by the key, not by the placement);
- ground=: the pixels the base build's key-on export renders 8-bit black and which are not bright (the ground the
  key blackens): those that leave black (and of them those whose largest code is over 4, and the largest code), those
  over 4 codes (per million ground pixels), the largest code and the
  mean code (8-bit, all three channels), before and after.
"""
import json
import re
import sys

import numpy as np
import tifffile

label, master_path, base_path, fix_path = sys.argv[1:5]
opts = dict(a.split('=', 1) for a in sys.argv[5:])
with tifffile.TiffFile(master_path) as t:
    desc = t.pages[0].description or ''
w_m = re.search(r'"white"\s*:\s*([0-9.eE+-]+)', desc)
assert w_m, 'no tone white in the master description'
white = float(w_m.group(1))
try:
    m = tifffile.memmap(master_path, mode='r')
except Exception:  # noqa: BLE001
    m = tifffile.imread(master_path)
H, W = m.shape[:2]


def load(p):
    if p.endswith('.f32'):
        return np.memmap(p, dtype='<f4', mode='r', shape=(H, W, 3)), True
    try:
        a = tifffile.memmap(p, mode='r')
    except Exception:  # noqa: BLE001
        a = tifffile.imread(p)
    assert a.dtype == np.uint16 and a.shape[:2] == (H, W), (p, a.dtype, a.shape)
    return a, False


b, hdr = load(base_path)
f, _ = load(fix_path)
keyed = np.memmap(opts['keyed'], dtype=np.uint8, mode='r', shape=(H, W)) if 'keyed' in opts else None
ground_src = load(opts['ground'])[0] if 'ground' in opts else None
z = lambda: {'holes': 0, 'neg_luma': 0, 'neg_channel': 0, 'in_gamut': 0}  # noqa: E731
n = {'bright': 0, 'bright_nonpos_luma': 0, 'base': z(), 'fix': z(), 'changed': 0, 'changed_in_gamut': 0,
     'changed_neg_channel': 0, 'changed_bright': 0, 'changed_dim': 0}
if keyed is not None:
    n.update({'keyed_px': 0, 'keyed_changed': 0, 'keyed_zero_base': 0, 'keyed_zero_fix': 0,
                  'keyed_holes_base': 0, 'keyed_holes_fix': 0})
if ground_src is not None:
    n.update({'ground_px': 0, 'ground_leave_black': 0, 'ground_leave_over4': 0, 'ground_leave_max': 0, 'ground_over4_base': 0, 'ground_over4_fix': 0,
              'ground_max_base': 0, 'ground_max_fix': 0, 'ground_sum_base': 0, 'ground_sum_fix': 0})
for ys in range(0, H, 256):
    ye = min(H, ys + 256)
    mc = np.asarray(m[ys:ye, :, :3], np.float32)
    bc = np.asarray(b[ys:ye, :, :3])
    fc = np.asarray(f[ys:ye, :, :3])
    bright = mc.max(axis=2) > 0.05 * white
    Y = 0.2126 * mc[..., 0] + 0.7152 * mc[..., 1] + 0.0722 * mc[..., 2]
    negc = mc.min(axis=2) < 0
    ing = ~negc
    if hdr and 'hdr' in base_path:
        black_b, black_f = (bc == 0).all(axis=2), (fc == 0).all(axis=2)
        changed = (bc.view(np.uint32) != fc.view(np.uint32)).any(axis=2)
    elif hdr:
        # sRGB-coded display values: black when the 16-bit code would be 128 or less (8-bit code 0).
        black_b = (np.floor(bc * 65535.0 + 0.5) <= 128).all(axis=2)
        black_f = (np.floor(fc * 65535.0 + 0.5) <= 128).all(axis=2)
        changed = (bc.view(np.uint32) != fc.view(np.uint32)).any(axis=2)
    else:
        b8 = ((bc.astype(np.uint32) + 128) // 257)
        f8 = ((fc.astype(np.uint32) + 128) // 257)
        black_b, black_f = (b8 == 0).all(axis=2), (f8 == 0).all(axis=2)
        changed = (bc != fc).any(axis=2)
    n['bright'] += int(bright.sum())
    n['bright_nonpos_luma'] += int((bright & (Y <= 0)).sum())
    for name, black in (('base', black_b), ('fix', black_f)):
        hole = bright & black
        n[name]['holes'] += int(hole.sum())
        n[name]['neg_luma'] += int((hole & (Y <= 0)).sum())
        n[name]['neg_channel'] += int((hole & negc).sum())
        n[name]['in_gamut'] += int((hole & ing & (Y > 0)).sum())
    n['changed'] += int(changed.sum())
    n['changed_in_gamut'] += int((changed & ing).sum())
    n['changed_neg_channel'] += int((changed & negc).sum())
    n['changed_bright'] += int((changed & bright).sum())
    n['changed_dim'] += int((changed & ~bright).sum())
    if keyed is not None:
        k = np.asarray(keyed[ys:ye]) == 1
        n['keyed_px'] += int(k.sum())
        n['keyed_changed'] += int((k & changed).sum())
        n['keyed_zero_base'] += int((k & (bc == 0).all(axis=2)).sum())
        n['keyed_zero_fix'] += int((k & (fc == 0).all(axis=2)).sum())
        n['keyed_holes_base'] += int((k & bright & black_b).sum())
        n['keyed_holes_fix'] += int((k & bright & black_f).sum())
    if ground_src is not None:
        g8 = (np.asarray(ground_src[ys:ye, :, :3]).astype(np.uint32) + 128) // 257
        g = (g8 == 0).all(axis=2) & ~bright
        n['ground_px'] += int(g.sum())
        leave = g & black_b & ~black_f
        n['ground_leave_black'] += int(leave.sum())
        lc = f8[leave].max(axis=1) if leave.any() else np.zeros(0, np.uint32)
        n['ground_leave_over4'] += int((lc > 4).sum())
        n['ground_leave_max'] = max(n['ground_leave_max'], int(lc.max()) if lc.size else 0)
        for name, c8 in (('base', b8), ('fix', f8)):
            gc = c8[g]
            n['ground_over4_' + name] += int((gc.max(axis=1) > 4).sum()) if gc.size else 0
            n['ground_max_' + name] = max(n['ground_max_' + name], int(gc.max()) if gc.size else 0)
            n['ground_sum_' + name] += int(gc.sum())
if ground_src is not None and n['ground_px']:
    gp = n['ground_px']
    for name in ('base', 'fix'):
        n['ground_mean_' + name] = round(n.pop('ground_sum_' + name) / (3 * gp), 6)
        n['ground_over4_per_million_' + name] = round(1e6 * n['ground_over4_' + name] / gp, 2)
    n['ground_leave_over4_per_million'] = round(1e6 * n['ground_leave_over4'] / gp, 2)
print(json.dumps({'label': label, 'white': white, 'size': [W, H], **n}))
