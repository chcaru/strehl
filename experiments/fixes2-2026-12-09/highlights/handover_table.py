"""Highlights lane: each fused plane's ratio fit and hand-over from a render's STREHL_HIGHLIGHT_REPORT.

  python handover_table.py <tag>

The render pass's whole-frame records (the last per plane; band-limited `partial` records skipped):
plane, companion plane (borrowed when it differs), ratio cells, ratio, hand-over median / spread /
sites, whether the +-0.03 gate applied (>= 400 sites and own plane, or a commanded ratio), and the
ladder's photosites that took a shorter rung.
"""
import json
import sys

tag = sys.argv[1]
rows = [json.loads(l) for l in open(f'C:/strehl-scratch/sw/fix2-highlights/out/{tag}/highlight-report.jsonl')]
last = {}
for r in rows:
    if 'refused' in r or r.get('partial'):
        continue
    last[r['plane']] = r
print('plane comp cells ratio hand_median spread sites gate_applies outside ladder_replaced')
for p in sorted(last):
    r = last[p]
    h = r.get('handover_median_spread_sites')
    borrowed = r['companion_plane'] != r['plane']
    sites = int(h[2]) if h else 0
    gate = sites >= 400 and (r['ratio_cells'] == 0 or not borrowed)
    out = h is not None and abs(h[0] - 1) > 0.03
    lad = (r.get('ladder') or {}).get('replaced')
    print(p, r['companion_plane'], r['ratio_cells'], '%.4f' % r['ratio'],
          '%.4f' % h[0] if h else '-', '%.4f' % h[1] if h else '-', sites, gate, out, lad)
