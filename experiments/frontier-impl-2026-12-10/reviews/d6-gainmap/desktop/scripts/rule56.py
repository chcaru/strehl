"""Review of the d6-gainmap desktop work: engineering rule 56 on both marks files.

usage: python -I rule56.py NEW_EXE WORK

Starting each case from the same baseline (the work folder's catalog, presets and marks after the round trip, saved
once to WORK/baseline/), both marks files are made: unreadable bytes, half written, a newer format, format 1 with
an extra field, and absent. Then this branch's desktop with STREHL_GAIN_MAP=on opens the photograph, tries a one-file
export through the control interface, and shuts down. Recorded per case: the export's reply, each marks file's bytes
before and after, the number of export-history entries and presets before and after, whether the presets file
changed, and (unreadable case) an offscreen screenshot of the Export station.
"""
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from rdesk import Desk, catalog_exports, sha, text  # noqa: E402

new, work = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
base = work / "baseline"
NAMES = ["catalog.json", "catalog.gain-map.json", "export-presets.json", "export-presets.gain-map.json"]
if not base.exists():
    base.mkdir()
    for n in NAMES:
        if (work / n).exists():
            shutil.copyfile(work / n, base / n)
valid_cat = json.loads((base / "catalog.gain-map.json").read_text(encoding="utf-8"))
valid_pre = json.loads((base / "export-presets.gain-map.json").read_text(encoding="utf-8"))


def body(case, valid):
    full = json.dumps(valid, indent=2).encode()
    return {"unreadable": b"\x00\xffnot json at all\n",
            "half-written": full[:len(full) // 2],
            "newer-format": json.dumps({**valid, "format": 2}).encode(),
            "extra-field": json.dumps({**valid, "labels": {"from": "a newer build"}}).encode(),
            "absent": None}[case]


report = {}
for case in ("unreadable", "half-written", "newer-format", "extra-field", "absent"):
    for n in NAMES:
        (work / n).unlink(missing_ok=True)
        if (base / n).exists():
            shutil.copyfile(base / n, work / n)
    for n, valid in (("catalog.gain-map.json", valid_cat), ("export-presets.gain-map.json", valid_pre)):
        b = body(case, valid)
        (work / n).unlink(missing_ok=True)
        if b is not None:
            (work / n).write_bytes(b)
    before = {n: sha(work / n) for n in NAMES}
    n_exports = len(catalog_exports(work))
    n_presets = len(json.loads((work / "export-presets.json").read_text(encoding="utf-8"))["presets"])
    r = {}
    if case == "unreadable":
        d = Desk(new, work, True, f"shot-{case}")
        r["screenshot"] = d.screenshot(work / "pictures" / "station-switch-on-marks-unreadable.png")
    d = Desk(new, work, True, f"r56-{case}").launch()
    code, reply, path = d.export(f"r56-{case}", format="avif", hdr=True, gain_map=True, quality=90, speed=10)
    r["one_file_export"] = {"exit": code, "reply": json.dumps(reply)[:400], "file": path.name if path else None}
    r["close"] = d.close()
    after = {n: sha(work / n) for n in NAMES}
    r["changed"] = {n: before[n] != after[n] for n in NAMES}
    r["marks_after"] = {n: (text(work / n) or "")[:300] for n in ("catalog.gain-map.json", "export-presets.gain-map.json")}
    r["exports_before_after"] = [n_exports, len(catalog_exports(work))]
    r["presets_before_after"] = [n_presets, len(json.loads((work / "export-presets.json").read_text(encoding="utf-8"))["presets"])]
    r["catalog_mentions_gain_map"] = "gain_map" in (text(work / "catalog.json") or "")
    report[case] = r
    print(case, json.dumps(r)[:900], flush=True)
# leave the work folder at its baseline
for n in NAMES:
    (work / n).unlink(missing_ok=True)
    if (base / n).exists():
        shutil.copyfile(base / n, work / n)
(work / "report-rule56.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
