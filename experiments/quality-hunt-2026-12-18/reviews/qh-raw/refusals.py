"""Review of qh-raw: across the renders in hand (lane qh-atlas's, read-only), which groups the four-shot
gate refused and why, and how far their members' exposure gains sit from member 1's.

Per render: groups by verdict and reason; for the groups refused or folded as one shot for an unmeasurable
fit (or the windows' 'fewer than five ... disagree'), the largest |gain - 1| over members 2 to 4, beside
the same for the groups that passed. Gains are the journal's (witness or windows, as measured).

Usage: python refusals.py RENDER_DIR [RENDER_DIR ...]
"""
import collections
import json
import os
import sys

import numpy as np

for d in sys.argv[1:]:
    p = os.path.join(d, "result.four-shot-groups.json")
    if not os.path.exists(p):
        continue
    j = json.load(open(p))
    g = j["groups"]
    cnt = collections.Counter()
    spread = collections.defaultdict(list)
    for r in g:
        reason = r.get("reason") or ""
        key = r.get("verdict", "?") + (": " + reason.split(" (")[0].split(":")[0][:60] if reason else "")
        cnt[key] += 1
        gains = [m.get("gain") for m in r.get("members", []) if m.get("gain") is not None]
        if gains:
            spread[key].append(max(abs(x - 1) for x in gains))
    print(f"{os.path.basename(d)} ({j.get('capture', '')}): {len(g)} groups; offsets {j.get('offsets_mode')}")
    for k, n in cnt.most_common():
        s = np.array(spread.get(k, [np.nan]))
        print(f"   {n:4d}  {k:70s}  max |gain - 1|: median {100 * np.nanmedian(s):.2f} %, "
              f"max {100 * np.nanmax(s):.2f} %")
