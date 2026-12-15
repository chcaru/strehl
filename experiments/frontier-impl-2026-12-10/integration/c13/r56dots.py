"""Rule 56 for a photograph's dots file: candidate 13 clears dots on the scratch run copy (the clicks lane
spot-tool recorded on this run), then candidates 10 and 7 open it, change exposure and save, then candidate 13
reads it back. Uses rdesk.py's Desk (scratch LOCALAPPDATA, catalog, presets, capture settings in WORK).

usage: python -I r56dots.py C13 C10 C7 WORK CLICKS
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from rdesk import Desk, sha  # noqa: E402

c13, c10, c7, work, clicks = (Path(a).resolve() for a in sys.argv[1:6])
run = work / "run"
dots = run / "result.strehl-ground-spots.json"
edits = run / "result.strehl-edits.json"
report = {}

d = Desk(c13, work, False, "dots-c13").launch()
cleared = 0
for c in json.loads(clicks.read_text(encoding="utf-8")):
    if "cleared" not in json.dumps(c.get("reply", {})):
        continue
    code, reply = d.call({"operation": "clear_ground_spot", "at": c["at"], "reach_px": 8})
    if code == 0 and "cleared" in json.dumps(reply):
        cleared += 1
    if cleared >= 5:
        break
snap = d.snapshot()
report["c13_write"] = {"cleared": cleared, "ground_spots": snap.get("ground_spots"), "close": d.close()}
report["after_c13"] = {"dots": sha(dots), "edits": sha(edits),
                       "dots_count": len(json.loads(dots.read_text(encoding="utf-8"))["ground_spots"]) if dots.exists() else None}
for label, exe in (("c10", c10), ("c7", c7)):
    before = {"dots": sha(dots), "edits": sha(edits)}
    d = Desk(exe, work, False, f"dots-{label}").launch()
    snap = d.snapshot()
    recipe = snap["development"]
    recipe["global"]["exposure"] = round(recipe["global"]["exposure"] + 0.1, 2)
    code, reply = d.call({"operation": "set_develop", "recipe": recipe})
    report[label] = {"set_develop": code, "close": d.close(),
                     "dots_unchanged": sha(dots) == before["dots"], "edits_changed": sha(edits) != before["edits"],
                     "exposure_written": json.loads(edits.read_text(encoding="utf-8"))["global"]["exposure"]}
d = Desk(c13, work, False, "dots-c13-back").launch()
snap = d.snapshot()
report["c13_back"] = {"ground_spots": snap.get("ground_spots"),
                      "exposure": snap["development"]["global"]["exposure"], "close": d.close()}
(work / "report-r56-dots.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
print(json.dumps(report, indent=1))
