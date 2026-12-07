"""Sentinel planes (V3): the stack's first, middle and last planes taken again after it, against the originals.

  python sentinel-analyse.py <series.jsonl> <stack label> <out.json>

For each sentinel plane (member 1 of its four-shot group) against member 1 of the same plane's base
group in the stack:
  - walk and scale: measure.register (512 px tiles, similarity about the frame centre), with the
    time between the two exposures;
  - focus: the stack's own base frames (member 1) at that plane and the six planes either side are a
    through-focus sweep; each tile's curve is fitted whole (measure.fit_curves) and the sentinel's
    per-tile contrast is put through measure.focus_offset: how far best focus has moved since.
Controls: the planted similarity on the first original reads back; member 3 of the original group
(same plane, same minute, a known whole-photosite step of the four-shot pattern) registers with zero
scale and reads a focus offset of zero.
"""
import json
import pathlib
import sys

import numpy as np

import measure as M

series, label, out = sys.argv[1], sys.argv[2], pathlib.Path(sys.argv[3])
rows = [json.loads(line) for line in open(series)]
start = [r for r in rows if r.get('event') == 'stack-start' and r.get('label') == label][-1]
end = [r for r in rows if r.get('event') == 'stack-end' and r.get('label') == label][-1]
sent = [r for r in rows if r.get('event') == 'sentinel' and r.get('label') == label][-1]
stack = end['folder']
base_shutter = start['shutter']
fr = M.frames_of(stack)
plane = {}
for focus, name, gid, member, shutter, ms in fr:
    if shutter == base_shutter:
        plane.setdefault(focus, {}).setdefault(member, (name, ms))
positions = sorted(plane)
sfr = M.frames_of(sent['folder'])
spos = {}
for focus, name, gid, member, shutter, ms in sfr:
    spos.setdefault(focus, {}).setdefault(member, (name, ms))
res = {'stack': stack, 'sentinel_folder': sent['folder'], 'planes': [], 'stack_seconds': end['wall_seconds']}
first_control = None
for z in sorted(spos):
    k = positions.index(z)
    o1_name, o1_ms = plane[z][1]
    s1_name, s1_ms = spos[z][1]
    d_o = M.load(stack, o1_name)
    ref = M.luma(d_o)
    tiles = M.pick_tiles(ref)
    if first_control is None:
        first_control = M.control(ref, tiles)
        res['control_registration'] = first_control
        print('control', first_control['read'], flush=True)
    d_s = M.load(sent['folder'], s1_name)
    fit, _ = M.register(ref, M.luma(d_s), tiles)
    o3 = M.load(stack, plane[z][3][0])
    fit3, _ = M.register(ref, M.luma(o3), tiles)
    del ref
    # through-focus from the stack's own planes around z
    lo, hi = max(0, k - 6), min(len(positions), k + 7)
    g, delta = M.greens(d_o)
    keep = M.glint_keep([g])
    C = M.Contrast(g.shape[1:], delta, keep)
    P = []
    for q in positions[lo:hi]:
        gq, _ = M.greens(M.load(stack, plane[q][1][0]))
        c, _ = C.powers(gq)
        P.append((c[..., 2] + c[..., 3]).reshape(-1))
    f = M.fit_curves(np.array(positions[lo:hi], float), np.array(P))
    slope = f['coef'][:, 1] + 2 * f['coef'][:, 2] * (z - f['zmid'])
    ins = np.isfinite(f['coef']).all(1) & (f['coef'][:, 2] < 0)
    flank = ins & (np.abs(slope) > np.nanpercentile(np.abs(slope[ins]), 50))

    def offset(d):
        gg, _ = M.greens(d)
        c, _ = C.powers(gg)
        return M.focus_offset(f, z, np.log(np.maximum((c[..., 2] + c[..., 3]).reshape(-1), 1e-30)), flank)
    fo_s = offset(d_s)
    fo_3 = offset(o3)
    row = {'plane': k, 'position': z, 'minutes_between': round((s1_ms - o1_ms) / 60000, 3),
           'walk_scale': {q: round(v, 4) for q, v in fit.items()},
           'control_member3': {q: round(v, 4) for q, v in fit3.items()},
           'focus_offset_units': {'value': round(fo_s[0], 3), 'se': round(fo_s[1], 3), 'tiles': fo_s[2]},
           'focus_offset_member3_control': {'value': round(fo_3[0], 3), 'se': round(fo_3[1], 3)},
           'sweep_planes': [int(lo), int(hi - 1)], 'sweep_valid_tiles': int(f['valid'].sum())}
    res['planes'].append(row)
    print(json.dumps(row), flush=True)
    del d_o, d_s, o3
out.write_text(json.dumps(res, indent=1))
