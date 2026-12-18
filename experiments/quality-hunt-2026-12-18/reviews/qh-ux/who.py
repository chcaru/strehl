"""Map captures to the owner's catalog subjects (scratch copy of projects.json), read only."""
import json
import pathlib
import sys
import datetime

cat = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8"))
root = pathlib.Path(sys.argv[2])
names = sys.argv[3:]


def plain(v):
    return v[4:] if isinstance(v, str) and v.startswith("\\\\?\\") else v


nodes = cat.get("nodes") or cat.get("projects") or []
by_id = {n.get("id"): n for n in nodes if isinstance(n, dict)}
hits = {}
for n in nodes:
    if not isinstance(n, dict):
        continue
    blob = json.dumps(n)
    for name in names:
        if name in blob:
            parent = by_id.get(n.get("parent"))
            hits.setdefault(name, []).append((n.get("name"), n.get("kind"), parent and parent.get("name")))
for name in names:
    m = root / name / "manifest.json"
    j = json.loads(m.read_text(encoding="utf-8")) if m.exists() else {}
    p = j.get("plan") or {}
    t = j.get("started_unix_ms")
    when = datetime.datetime.fromtimestamp(t / 1000).strftime("%Y-%m-%d %H:%M") if t else "?"
    sub = (p.get("subject") or {}).get("provenance", {}).get("kind")
    print(name, when, j.get("capture_kind"), j.get("planned_planes"), p.get("step"), p.get("start"), p.get("end"),
          "subject:", sub, "catalog:", hits.get(name, "-"), sep="\t")
