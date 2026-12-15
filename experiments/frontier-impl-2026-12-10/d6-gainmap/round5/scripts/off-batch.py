"""Lane d6-gainmap round 5: the batch with STREHL_GAIN_MAP unset and the Full preset still marked "Both in one file"
(after batch.py). Only Full is ticked. The station's result must say the preset asks for one file, the choice is
switched off and the HDR file was written; the file is a plain HDR AVIF (no tmap brand); the marks files unchanged.

usage: python -I off-batch.py EXE WORK
"""
import hashlib
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import batch as B  # noqa: E402


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else None


def main():
    exe, work = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
    presets = json.loads((work / "export-presets.json").read_text(encoding="utf-8"))
    for p in presets["presets"]:
        p["enabled"] = p["id"] == B.FULL
    (work / "export-presets.json").write_text(json.dumps(presets, indent=1), encoding="utf-8")
    marks = {n: sha(work / n) for n in ("export-presets.gain-map.json", "catalog.gain-map.json")}
    before = set((work / "run").glob("*.avif"))
    d = B.Desk(exe, work, False, "off").launch()
    report = {"one_file": d.result["export_capabilities"]["station"]["one_file"],
              "ticked": [t["summary"] for t in d.result["export_capabilities"]["station"]["ticked"]]}
    code, out, err = d.ctl("export-ticked", timeout=120)
    report["request"] = [code, out[-300:]]
    while True:
        time.sleep(2.0)
        station = d.snapshot()["export_capabilities"]["station"]
        if not station["running"]:
            break
    report["result"], report["error"] = station["result"], station["error"]
    report["close"] = d.close()
    written = sorted(set((work / "run").glob("*.avif")) - before)
    report["written"] = [p.name for p in written]
    report["brands"] = [p.read_bytes()[8:32].decode("latin-1") for p in written]
    report["marks_unchanged"] = marks == {n: sha(work / n) for n in marks}
    (work / "report-off.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
