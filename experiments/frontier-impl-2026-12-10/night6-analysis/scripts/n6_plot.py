"""Night 6 analysis: the decay figure. Per group, the median Qa of its four frames against minutes since the
furnace's first idle read, nights 4 to 6, from n6_settle.py's settle.json. The grey band is the 5th to 95th
percentile of the group medians of every block that started 10.5 min or more after a stop (night 4's A3 and night 5's
ordinary Start left out: soft for a reason the furnace's decay does not explain).

  python n6_plot.py <settle.json> <out png>
"""
import json
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

S = json.load(open(sys.argv[1]))
byg = {}
for d in S['decay']:
    if d['min_since_stop'] is None or d['min_since_stop'] < 0:
        continue
    byg.setdefault((d['night'], d['block'], d['t_ms']), []).append(d)
pts = {4: [], 5: [], 6: []}
still = []
for (n, b, t), v in byg.items():
    m = v[0]['min_since_stop']
    q = float(np.median([x['Qa'] for x in v]))
    pts[n].append((m, q))
    if v[0]['min_since_stop'] >= 10.5 and b not in ('A3_1', 'ordinary'):
        still.append(q)
lo, hi = np.percentile(still, [5, 95])
fig, ax = plt.subplots(figsize=(8, 4.6), dpi=150)
ax.axhspan(lo, hi, color='#e6e6e6', zorder=0, lw=0)
ax.text(24.6, hi + 0.004, 'still blocks, 5th to 95th percentile', ha='right', va='bottom', color='#666666',
        fontsize=8)
style = {4: ('#257de0', 'o', 'night 4 (fan on)'), 5: ('#f47230', 's', 'night 5 (fan on)'),
         6: ('#00b894', '^', 'night 6 (fan off)')}
for n, p in pts.items():
    p = np.array(sorted(p))
    c, mk, lab = style[n]
    ax.scatter(p[:, 0], p[:, 1], s=16, c=c, marker=mk, label=lab, edgecolors='white', linewidths=0.5, zorder=3)
for x, lab in ((13, '13 min (proposed)'), (15, '15 min (today)')):
    ax.axvline(x, color='#666666', lw=1, ls='--', zorder=1)
    ax.text(x + 0.15, 0.735, lab, color='#666666', fontsize=8, rotation=90, va='bottom')
ax.set_xlim(0, 25)
ax.set_ylim(0.72, 1.08)
ax.set_xlabel('minutes after the furnace stopped (first idle thermostat read)', color='#191919')
ax.set_ylabel('Qa, group median (detail along y against x,\nrelative to a still reference)', color='#191919')
ax.set_title('Beetle at f/8, 1 s: Qa per four-shot group against time since a furnace stop', fontsize=10,
             color='#191919', loc='left')
ax.text(0.2, 1.072, 'Each night against its own still reference; night 4 rescaled from C7 group 1 (x 1.0102) or n1 '
        '(/ 0.917). Running blocks not shown.', fontsize=7, color='#666666', va='top')
for s in ('top', 'right'):
    ax.spines[s].set_visible(False)
ax.grid(axis='y', color='#eeeeee', lw=0.8)
ax.legend(loc='lower right', frameon=False, fontsize=8)
fig.tight_layout()
fig.savefig(sys.argv[2])
print('band', round(lo, 3), round(hi, 3), 'from', len(still), 'groups')
