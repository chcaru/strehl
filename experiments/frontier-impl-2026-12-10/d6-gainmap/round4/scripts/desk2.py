"""Lane d6-gainmap, job 2, follow-up: (1) with the switch unset, a fresh workspace exports and writes no marks file
anywhere; (2) the Export station's history after the round trip, with the mark and with the mark removed (the file
tells), at a height that shows every row.

usage: python -I desk2.py NEW_EXE WORK
"""
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import desk as D  # noqa: E402


def main():
    new, work = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
    run = work / "run"
    report = {}
    # (1) A fresh workspace, switch unset.
    fresh = work / "fresh-off"
    (fresh / "state").mkdir(parents=True)
    (fresh / "out").mkdir()
    shutil.copyfile(work / "capture.json", fresh / "capture.json")
    D.make_catalog(run, fresh / "catalog.json")
    d = D.Desk(new, fresh, run, fresh / "catalog.json", False, "off").launch()
    code, reply, path = d.export("off-check", format="avif", hdr=True, quality=90, speed=10)
    report["off_export"] = [code, str(path) if path else None, D.sha(path) if path else None]
    report["off_close"] = d.close()
    report["off_marks_files"] = sorted(str(p) for p in list(fresh.rglob("*gain-map*")) + list(run.glob("*gain-map*")))
    report["off_catalog_has_gain_map_text"] = "gain_map" in (fresh / "catalog.json").read_text(encoding="utf-8")
    # (2) The history after the round trip, tall enough for every row.
    pictures = work / "pictures"
    for label, drop in (("after-older-builds-tall", False), ("mark-lost-file-tells-tall", True)):
        marks = work / "catalog.gain-map.json"
        kept = marks.read_bytes()
        if drop:
            marks.unlink()
        d = D.Desk(new, work, run, work / "catalog.json", True, f"shot2-{label}")
        copy = work / f"catalog-shot2-{label}.json"
        shutil.copyfile(work / "catalog.json", copy)
        code, out, err = d.ctl("screenshot", "--open-run", str(run), "--catalog", str(copy), "--capture-settings",
                               str(work / "capture.json"), "--output-dir", str(work / "out"), "--route", "export",
                               "--size", "1680x1700", "--png", str(pictures / f"export-station-{label}.png"),
                               timeout=300, session=False)
        report[f"shot_{label}"] = code
        if drop:
            marks.write_bytes(kept)
    (work / "report2.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
