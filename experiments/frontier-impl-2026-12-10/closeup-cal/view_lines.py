"""Print the plan view fields of a rig driver log's JSON lines (read only)."""
import json
import re
import sys

with open(sys.argv[1], encoding="utf-8", errors="replace") as f:
    for n, line in enumerate(f, 1):
        if '"view"' not in line:
            continue
        i = line.find("{")
        try:
            v = json.loads(line[i:])
        except json.JSONDecodeError:
            m = re.search(r'"view": (\{.*?\]\})', line)
            print(n, "unparsed", m.group(1)[:1500] if m else line[:300])
            continue
        print(n, json.dumps(v.get("view"), indent=1)[:3000])
        for k in ("disk", "footer", "storage_required_bytes", "storage_frame_bytes", "free_bytes"):
            if k in v:
                print(" ", k, v[k])
