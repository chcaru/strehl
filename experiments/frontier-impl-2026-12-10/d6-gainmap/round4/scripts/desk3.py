"""Lane d6-gainmap, job 2: the history's label for a one-file export, with its mark and with the mark removed (an
older build's loss simulated): the file tells. A fresh workspace with the switch on; one one-file export.

usage: python -I desk3.py NEW_EXE WORK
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
    w = work / "fresh-on"
    (w / "state").mkdir(parents=True)
    (w / "out").mkdir()
    shutil.copyfile(work / "capture.json", w / "capture.json")
    D.make_catalog(run, w / "catalog.json")
    report = {}
    d = D.Desk(new, w, run, w / "catalog.json", True, "on").launch()
    code, reply, path = d.export("one-file-fresh", format="avif", hdr=True, gain_map=True, quality=90, speed=10)
    report["export"] = [code, str(path) if path else None]
    report["close"] = d.close()
    marks = w / "catalog.gain-map.json"
    report["marks"] = json.loads(marks.read_text(encoding="utf-8"))
    for label, drop in (("with-mark", False), ("mark-removed", True)):
        kept = marks.read_bytes()
        if drop:
            marks.unlink()
        d = D.Desk(new, w, run, w / "catalog.json", True, f"shot-{label}")
        copy = w / f"catalog-shot-{label}.json"
        shutil.copyfile(w / "catalog.json", copy)
        code, out, err = d.ctl("screenshot", "--open-run", str(run), "--catalog", str(copy), "--capture-settings",
                               str(w / "capture.json"), "--output-dir", str(w / "out"), "--route", "export",
                               "--size", "1680x1050", "--png",
                               str(work / "pictures" / f"export-history-one-file-{label}.png"), timeout=300,
                               session=False)
        report[f"shot_{label}"] = code
        if drop:
            marks.write_bytes(kept)
    (work / "report3.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
