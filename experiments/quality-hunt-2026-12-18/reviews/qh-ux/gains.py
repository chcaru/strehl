"""Member gains from a render's result.four-shot-groups.json (read only).

python -I gains.py DIR [DIR ...]
Per render: groups, groups with a member gain 2 % or more off member 1, worst, the worst planes, the
95th percentile of |gain - 1|, and the correlation of a group's gains with time inside the group
(a slow lamp drift makes member 4 differ most from member 1; random flicker does not).
"""
import json
import pathlib
import statistics
import sys

for d in sys.argv[1:]:
    j = json.loads((pathlib.Path(d) / "result.four-shot-groups.json").read_text(encoding="utf-8"))
    groups = j["groups"]
    rows = []
    devs = []
    by_member = {2: [], 3: [], 4: []}
    for g in groups:
        ms = g.get("members") or []
        gains = [(m["member"], m.get("gain")) for m in ms if m.get("gain") is not None]
        if not gains:
            continue
        worst = max(gains, key=lambda x: abs(x[1] - 1))
        for k, v in gains:
            devs.append(abs(v - 1))
            by_member.setdefault(k, []).append(v - 1)
        rows.append((abs(worst[1] - 1), g.get("plane"), g.get("frame"), worst[0], worst[1], g.get("verdict")))
    rows.sort(reverse=True)
    devs.sort()
    p95 = devs[int(0.95 * (len(devs) - 1))] if devs else float("nan")
    over = sum(1 for r in rows if r[0] >= 0.02)
    print(f"{d}: groups {len(groups)} with gains {len(rows)}; over 2 %: {over}; worst "
          f"{rows[0][0]*100:.1f} % (plane {rows[0][1]}, member {rows[0][3]}); p95 |gain-1| {p95*100:.2f} %")
    print("   mean signed gain-1 by member:", {k: round(100 * statistics.mean(v), 2) for k, v in by_member.items() if v},
          " sd:", {k: round(100 * statistics.pstdev(v), 2) for k, v in by_member.items() if v})
    print("   top:", [(f"plane {r[1]} frame {r[2]} m{r[3]} {100*(r[4]-1):+.1f}% {r[5]}") for r in rows[:6]])
