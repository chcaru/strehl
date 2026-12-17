"""Lane gain-map-on: with the choice on by default, every preset that does not choose it writes the same file as
candidate 16 (main's desktop code); with STREHL_GAIN_MAP=off the desktop is candidate 16's, stored choices included.

usage: python -I ident.py C16_EXE BRANCH_EXE

Arms, each a fresh headless desktop and workspace, one at a time, the station's batch (`export-ticked`):
  A  candidate 16, unset          the owner's presets copied (Web, HDR, Print ticked) plus an sRGB twin of Web;
  B  this branch, unset (on)      no marks file                       -- harlequin and scarab
  C  candidate 16, unset          the same presets, Web marked "Both in one file" by a build that offers it
  D  this branch, STREHL_GAIN_MAP=off  the same marks                 -- harlequin
B against A and D against C (and D against A): every file equal byte for byte except the Exif date of writing.
Snapshots: the station's ticked summaries, `one_file`, the result line. State files hashed before and after.
"""
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lane as L  # noqa: E402

C16, BRANCH = (Path(a).resolve() for a in sys.argv[1:3])
WORK = L.SCRATCH / "work" / "ident"
ARMS = [("A", C16, None, "harlequin", False), ("B", BRANCH, None, "harlequin", False),
        ("A", C16, None, "scarab", False), ("B", BRANCH, None, "scarab", False),
        ("C", C16, None, "harlequin", True), ("D", BRANCH, "off", "harlequin", True)]


def one(arm, exe, gain_map, photo, marked):
    L.quiet_wait()
    run = L.run_copy(photo)
    run_before = {f: L.sha(run / f) for f in L.COPY}
    work = WORK / f"{arm}-{photo}"
    presets = L.owner_presets()
    marks = {L.preset_id(presets, "Web")} if marked else None
    L.workspace(work, [run], presets, marks)
    report = {"arm": arm, "exe": str(exe), "exe_sha256": L.sha(exe), "STREHL_GAIN_MAP": gain_map, "photo": photo,
              "marks_written_here": sorted(marks) if marks else None, "state_before": L.state_files(work)}
    before = {p.name for p in run.iterdir()}
    d = L.Desk(exe, work, f"{arm}-{photo}", gain_map)
    try:
        snap = d.launch(run)
        station = snap["export_capabilities"]["station"]
        report["station_before"] = {k: station.get(k) for k in ("ticked", "one_file", "result", "error")}
        code, station = d.export_ticked()
        report["export_ticked_exit"] = code
        report["station_after"] = {k: station.get(k) for k in ("result", "error", "one_file")}
        history = d.snapshot().get("photo_history") or {}
        report["photo_history"] = {"error": history.get("error"), "exports": len(history.get("exports") or [])}
    finally:
        report["close"] = d.close()
    files = work / "files"
    files.mkdir()
    report["files"] = {}
    for p in L.new_files(run, before):
        shutil.move(str(p), files / p.name)
        report["files"][p.name] = {"bytes": (files / p.name).stat().st_size, "sha256": L.sha(files / p.name)}
    report["state_after"] = L.state_files(work)
    report["run_unchanged"] = {f: L.sha(run / f) == h for f, h in run_before.items()}
    catalog = json.loads((work / "catalog.json").read_text(encoding="utf-8"))
    report["catalog_names_gain_map"] = "gain_map" in (work / "catalog.json").read_text(encoding="utf-8")
    report["presets_name_gain_map"] = "gain_map" in (work / "export-presets.json").read_text(encoding="utf-8")
    report["exports_recorded"] = len(catalog.get("photo_exports", []))
    (work / "report.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    print(json.dumps({k: report[k] for k in ("arm", "photo", "export_ticked_exit", "station_after", "close")}),
          flush=True)
    return report


def compare(a, b, label):
    wa, wb = WORK / a / "files", WORK / b / "files"
    names_a, names_b = sorted(p.name for p in wa.iterdir()), sorted(p.name for p in wb.iterdir())
    rows = [f"{label}: files {names_a} / {names_b}; names equal {names_a == names_b}"]
    ok = names_a == names_b and len(names_a) > 0
    for n in names_a:
        if (wb / n).exists():
            same, detail = L.same_but_dates(wa / n, wb / n)
            ok &= same
            rows.append(f"  {n}: {(wa / n).stat().st_size} bytes; same but the date: {same} ({detail})")
    return ok, rows


def main():
    WORK.mkdir(parents=True, exist_ok=True)
    reports = {}
    # Candidate 17, second pass: `--small` runs the two harlequin arms A and B only (four export pairs).
    arms = [x for x in ARMS if x[3] == "harlequin" and x[0] in "AB"] if "--small" in sys.argv else ARMS
    for arm, exe, gain_map, photo, marked in arms:
        key = f"{arm}-{photo}"
        if "--compare-only" in sys.argv:  # the exports already made; compare again (after the date mask widened)
            reports[key] = json.loads((WORK / key / "report.json").read_text(encoding="utf-8"))
        else:
            reports[key] = one(arm, exe, gain_map, photo, marked)
    lines, ok_all = [], True
    for a, b in (("A-harlequin", "B-harlequin"), ("A-scarab", "B-scarab"), ("C-harlequin", "D-harlequin"),
                 ("A-harlequin", "D-harlequin")):
        if a not in reports or b not in reports:
            continue
        ok, rows = compare(a, b, f"{a} vs {b}")
        ok_all &= ok
        lines += rows + [f"  verdict {ok}"]
    for a, b in (("A-harlequin", "B-harlequin"), ("A-scarab", "B-scarab"), ("C-harlequin", "D-harlequin")):
        if a not in reports or b not in reports:
            continue
        ra, rb = reports[a], reports[b]
        same_ticked = ra["station_before"]["ticked"] == rb["station_before"]["ticked"]
        same_result = ra["station_after"]["result"] == rb["station_after"]["result"]
        lines.append(f"{a} vs {b}: ticked summaries equal {same_ticked}; result line equal {same_result}; "
                     f"one_file {ra['station_before']['one_file']} / {rb['station_before']['one_file']}")
        ok_all &= same_ticked and same_result
    for key, r in reports.items():
        made = [n for n in ("catalog.gain-map.json", "export-presets.gain-map.json")
                if r["state_before"][n] != r["state_after"][n]]
        lines.append(f"{key}: marks files changed {made}; catalog names gain_map {r['catalog_names_gain_map']}; "
                     f"presets name gain_map {r['presets_name_gain_map']}; exports recorded {r['exports_recorded']}; "
                     f"run copy unchanged {all(r['run_unchanged'].values())}; result {r['station_after']['result']!r}")
        ok_all &= not made and not r["catalog_names_gain_map"] and not r["presets_name_gain_map"] \
            and all(r["run_unchanged"].values()) and not r["station_after"]["error"]
    lines.append(f"ALL PASS: {ok_all}")
    text = "\n".join(lines) + "\n"
    (WORK / "ident.txt").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
