"""Variants of the hold and the ease against the approved panels and the main build (crops only).
  python varcmp.py"""
import json
import numpy as np
from PIL import Image
import rr
WT = rr.pathlib.Path('C:/strehl-scratch/impl/wt/review-relief/experiments/frontier-impl-2026-12-10/screen-rest/pictures')
out = {}
for tag, x, y in (('harl', 6800, 3000), ('scarab', 6400, 3000)):
    sz = rr.sizes(tag); W, H = sz['full']
    ref = np.asarray(Image.open(WT / f'd4-{tag}-full-x{x}-y{y}-s400-today-vs-specstage-relief0.6-unmatched-vs-matched.png').convert('RGB'))[:400, 812:1212].astype(int)
    t = rr.to8(rr.u16(tag, 'sdr-full-0.00.u16', (W, H))[y:y + 400, x:x + 400]); lt = rr.light8(t); m = lt > 1e-3
    main = rr.to8(rr.u16(tag, 'sdr-full-1.00.u16', (W, H))[y:y + 400, x:x + 400])
    row = {}
    crops = [t, ref.astype(np.uint8), main]
    for v in ('def', 'q75', 'q00', 'e4'):
        a = np.memmap(rr.SCR / 'v' / f'{tag}-{v}' / 'sdr-full-1.00.u16', np.uint16, 'r', shape=(H, W, 3))[y:y + 400, x:x + 400]
        b = rr.to8(a)
        d = np.abs(b.astype(int) - ref).max(-1)
        lb = rr.light8(b)
        ch = np.log2(np.maximum(lb[m], 1e-6) / np.maximum(lt[m], 1e-6))
        row[v] = {'vs_approved_mean_p95': [round(float(d.mean()), 2), float(np.percentile(d, 95))],
                  'change_p5_p50_p95': [round(float(np.percentile(ch, q)), 3) for q in (5, 50, 95)],
                  'equals_main_build': bool(np.array_equal(b, main))}
        if v in ('q75', 'e4'):
            crops.append(b)
    out[tag] = row
    rr.panel(rr.PICS / f'variants-{tag}-x{x}-y{y}-s400-today-approved-build-holdq75-ease4.png', crops)
    print(tag, json.dumps(row))
(rr.RES / 'variants.json').write_text(json.dumps(out, indent=1))
