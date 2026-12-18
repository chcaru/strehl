"""Copy one saved render (photo, log, edits, evidence; no master, no RAWs) into scratch, with a
one-run catalog. The owner's library is only read.

python -I fixture.py OWNER_CATALOG_COPY RUN_DIR OUT_DIR
"""
import json
import pathlib
import shutil
import sys

cat_path, run, out = (pathlib.Path(a) for a in sys.argv[1:4])
run = run.resolve()
cat = json.loads(cat_path.read_text(encoding="utf-8"))


def plain(v):
    return v[4:] if isinstance(v, str) and v.startswith("\\\\?\\") else v


def remap(v, fixture):
    if isinstance(v, dict):
        return {k: remap(x, fixture) for k, x in v.items()}
    if isinstance(v, list):
        return [remap(x, fixture) for x in v]
    v = plain(v)
    if isinstance(v, str) and v.lower().startswith(str(run).lower()):
        return str(fixture) + v[len(str(run)):]
    return v


records = [r for r in cat["runs"] if pathlib.Path(plain(r["directory"])).resolve() == run]
assert len(records) == 1, len(records)
fixture = out / "fixture" / run.name
fixture.mkdir(parents=True)
for name in ("render.log", "result.tiff", "result.strehl-edits.json", "evidence.strehl", "live.strehl",
             "highlight-report.jsonl", "result.partial.depth.json", "result.partial.depth.tif"):
    if (run / name).is_file():
        shutil.copyfile(run / name, fixture / name)
state = out / "state" / "Strehl"
state.mkdir(parents=True)
record = remap(records[0], fixture)
catalog = {"layout": cat.get("layout", {}), "runs": [record], "nodes": [], "selected": None, "next_node_id": 1}
(state / "projects.json").write_text(json.dumps(catalog, indent=2), encoding="utf-8")
print(fixture)
print(state / "projects.json")
