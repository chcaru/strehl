import json
import os
import sys

path = sys.argv[1]
with open(path, "r", encoding="utf-8") as handle:
    data = json.load(handle)

print("top-level keys:", list(data.keys()))
for key, value in data.items():
    if isinstance(value, list):
        print(key, "list", len(value))
    elif isinstance(value, dict):
        print(key, "dict", len(value))
    else:
        print(key, repr(value)[:80])

nodes = data.get("nodes") or data.get("projects") or []
print("--- nodes sample keys:", list(nodes[0].keys()) if nodes else None)
by_id = {n.get("id"): n for n in nodes}
for n in nodes:
    kind = n.get("kind")
    name = n.get("name")
    parent = n.get("parent_id", n.get("parent"))
    extra = ""
    if isinstance(kind, dict):
        kind_name = list(kind.keys())[0]
    else:
        kind_name = kind
    src = n.get("source") or n.get("path") or ""
    print(f"{n.get('id')!s:>5} parent={parent!s:>5} {kind_name!s:<10} {name!r} {str(src)[:70]}")

runs = data.get("runs", [])
print("--- runs:", len(runs), "keys:", list(runs[0].keys()) if runs else None)
for r in runs:
    d = r.get("directory")
    out = r.get("output")
    exists = os.path.isdir(d) if d else False
    print(f"stack={r.get('stack_id', r.get('stack'))!s:>5} status={r.get('status')!s:<10} frames={r.get('frames', r.get('frame_count'))!s:>5} exists={exists} {d}")
