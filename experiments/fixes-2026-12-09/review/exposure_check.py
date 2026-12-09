"""Review of audit row 1's exposure fact: where do the in-focus RAW samples sit against the clip, per
channel, and what would +1 / +2 / +3 stops clip?

  python exposure_check.py <stack> <plane> [<plane> ...]

For each named plane, member 1 of its base group (the last base group of the plane, as the capture lane
chose) and, if present, the highlight-tier groups of the same plane, decoded with the capture lane's
loader (rawpy, raw_image_visible copied inside the context, active area, black removed). "Lit" samples:
the quad (2x2 site) green mean above 16x the frame's 5th-percentile quad green (the ground) and above
20 DN. Per channel (R, G1+G2, B) and for the per-quad max channel: percentiles of lit samples in stops
under the clip (16383 - black), and the share of lit samples (and of lit quads, any channel) that sit at
the clip now or would at +1, +2, +3 stops. Also the in-focus share: quads whose local green contrast
(|Laplacian| of the quad green, 3x3) is in the top third, so defocused body does not dominate.
Captures are read-only; restored RAWs live in AUDIT_SCRATCH and are deleted at once.
"""
import json
import os
import pathlib
import sys

import numpy as np
from scipy import ndimage

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / 'audit-2026-12-08' / 'capture'))
os.environ.setdefault('AUDIT_SCRATCH', r'C:\strehl-scratch\sw\review\raw')
import common  # noqa: E402

stack = sys.argv[1]
planes = [int(p) for p in sys.argv[2:]]
gs = common.groups(stack)
out = {}
for plane in planes:
    for g in [g for g in gs if g['plane'] == plane]:
        cfa, clip, pat, meta = common.decode(stack, g['files'][0])
        full = 16383 - meta['black']
        q = {}
        for y in (0, 1):
            for x in (0, 1):
                q.setdefault(pat[y][x][0], []).append(cfa[y::2, x::2])
        R, B = q['R'][0], q['B'][0]
        G = 0.5 * (q['G'][0] + q['G'][1])
        Gmax = np.maximum(q['G'][0], q['G'][1])
        ground = np.percentile(G, 5)
        lit = (G > max(16 * max(ground, 1.0), 20.0))
        lap = np.abs(ndimage.laplace(ndimage.uniform_filter(G, 2)))
        sharp = lit & (lap > np.percentile(lap[lit], 66.7))
        mx = np.maximum(np.maximum(R, Gmax), B)
        row = {'tier': g['tier'], 'shutter_s': g['shutter'], 'group': g['group'], 'black': meta['black'],
               'raw_max': meta['raw_max'], 'ground_G_DN': float(ground), 'lit_quads': int(lit.sum()),
               'lit_share': float(lit.mean())}
        for name, ch in (('R', R), ('G', G), ('B', B), ('max', mx)):
            for sel_name, sel in (('lit', lit), ('sharp', sharp)):
                v = np.maximum(ch[sel], 0.5)
                st = np.log2(full / v)
                row[f'{name}_{sel_name}_stops_under'] = {f'p{p}': float(np.percentile(st, 100 - p)) for p in
                                                        (50, 90, 99, 99.9, 99.99)}
                row[f'{name}_{sel_name}_clip_share'] = {f'+{k}': float((v * 2 ** k >= full * 0.98).mean())
                                                       for k in (0, 1, 2, 3)}
        out[f"{plane}-{g['tier']}-{g['group']}"] = row
        print(plane, g['tier'], g['shutter'], json.dumps({k: v for k, v in row.items() if k.startswith(('G_lit', 'max_lit', 'R_lit', 'B_lit', 'lit', 'ground'))}), flush=True)
name = pathlib.Path(stack).name
pathlib.Path(__file__).with_name('results').mkdir(exist_ok=True)
json.dump(out, open(pathlib.Path(__file__).with_name('results') / f'exposure-{name}.json', 'w'), indent=1)
