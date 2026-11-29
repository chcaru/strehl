"""One line per arm from a replay's JSON lines (the `replay` test, N4_REPLAY_OUT).

  python summarise.py <replay.jsonl> [...]

glow: mean excess of the output's green over the far ground (DN above black, quad grid),
by distance from the subject (quad px). agree: rms of the level-K Gaussian of output minus
the independent reference (DN), edge and rest samples. far corr: the correction on the far
ground (mean, p1, p99, DN).
"""

import json
import sys

for path in sys.argv[1:]:
    print(f"== {path}")
    for line in open(path):
        d = json.loads(line)
        if "error" in d:
            print(d["arm"], "ERROR", d["error"])
            continue
        glow = " ".join(f"{r['quad_px'][0]}-{r['quad_px'][1]}:{r['excess_dn']:.1f}" for r in d["glow"])
        a = d["agree_independent"] or {}
        c = d["correction"]
        far = "-" if c is None else f"{c['far_ground_mean']:.2f} [{c['far_ground_p1']:.2f}, {c['far_ground_p99']:.2f}]"
        agree = f"edge {a.get('edge_rms_dn', float('nan')):.1f} rest {a.get('rest_rms_dn', float('nan')):.1f}"
        print(f"{d['arm']:>12} K={d['level']} far {d['far_ground_dn']:.2f} | glow {glow} | agree {agree} | far corr {far}")
