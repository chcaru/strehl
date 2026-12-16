"""Lane gain-map-on: rule 56 round trip with the installed build, candidate 16 (a scratch copy of its package).

usage: python -I rt.py C16_EXE BRANCH_EXE

One scratch workspace, two run copies (harlequin, scarab), the owner's presets copied with only Web ticked.
Before step 1 the presets' marks file holds Web and an id with no preset (as a build that offers the choice writes
it); the branch's first presets save drops the stale id, so the marks file after step 1 is written by the branch.
  1  this branch, unset (on): opens the harlequin, exports the ticked Web preset ("Both in one file") through the
     station's batch, which also remembers the folder (a presets save) and records the export (a catalog save).
  2  candidate 16, unset: opens the scarab, exports the ticked Web preset (an HDR file, and its note), remembering
     that subject's folder (its own presets save) and recording the export (its own catalog save).
  3  this branch, unset: opens the harlequin again; the choice and the one-file history entry must be back.
  4  this branch, STREHL_GAIN_MAP=off: opens the harlequin; nothing of the choice shown, nothing written.
After each step: the four state files hashed and kept; the presets and catalog compared field by field.
"""
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lane as L  # noqa: E402

C16, BRANCH = (Path(a).resolve() for a in sys.argv[1:3])
WORK = L.SCRATCH / "work" / "rt"
STATE = ("catalog.json", "catalog.gain-map.json", "export-presets.json", "export-presets.gain-map.json")


def keep(step):
    folder = WORK / f"state-{step}"
    folder.mkdir()
    for n in STATE:
        if (WORK / n).exists():
            shutil.copyfile(WORK / n, folder / n)
    return L.state_files(WORK)


def load(step, name):
    p = WORK / f"state-{step}" / name
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def brands(path):
    head = Path(path).read_bytes()[:64]
    size = int.from_bytes(head[:4], "big")
    return [head[i:i + 4].decode("latin-1") for i in range(16, min(size, 64), 4)] if head[4:8] == b"ftyp" else []


def step(n, exe, gain_map, run, export=True):
    L.quiet_wait()
    before = {p.name for p in run.iterdir()}
    d = L.Desk(exe, WORK, f"step{n}", gain_map)
    out = {"step": n, "exe_sha256": L.sha(exe), "STREHL_GAIN_MAP": gain_map, "run": run.name}
    try:
        snap = d.launch(run)
        out["error"] = snap.get("error")
        out["photo_ready"] = snap.get("photo_ready")
        out["station_before"] = {k: snap["export_capabilities"]["station"].get(k)
                                 for k in ("ticked", "one_file", "error")}
        history = snap.get("photo_history") or {}
        out["history_before"] = {"error": history.get("error"), "exports": len(history.get("exports") or [])}
        if export:
            code, station = d.export_ticked()
            out["export_ticked_exit"] = code
            out["station_after"] = {k: station.get(k) for k in ("result", "error", "one_file")}
            snap = d.snapshot()
            out["error_after"] = snap.get("error")
    finally:
        out["close"] = d.close()
    files = WORK / f"files-{n}"
    files.mkdir()
    out["files"] = {}
    for p in L.new_files(run, before):
        shutil.move(str(p), files / p.name)
        out["files"][p.name] = {"bytes": (files / p.name).stat().st_size, "brands": brands(files / p.name)}
    out["state"] = keep(n)
    print(json.dumps({k: out.get(k) for k in ("step", "error", "station_before", "station_after", "files", "close")}),
          flush=True)
    return out


def main():
    harlequin, scarab = L.run_copy("harlequin"), L.run_copy("scarab")
    presets = L.owner_presets()
    for p in presets["presets"]:
        p["enabled"] = p["name"] == "Web"
    web = L.preset_id(presets, "Web")
    if "--check-only" in sys.argv:  # the steps already run; judge their kept state again (checks corrected)
        report = json.loads((WORK / "rt.json").read_text(encoding="utf-8"))
        report["first_checks"] = report.pop("checks")
    else:
        L.workspace(WORK, [harlequin, scarab], presets, {web, L.STALE_ID})
        report = {"written_here": keep(0)}
        report["steps"] = [step(1, BRANCH, None, harlequin), step(2, C16, None, scarab),
                           step(3, BRANCH, None, harlequin, export=False),
                           step(4, BRANCH, "off", harlequin, export=False)]
    checks = []

    def check(label, ok):
        checks.append(f"{'PASS' if ok else 'FAIL'}  {label}")

    s1, s2, s3, s4 = report["steps"]
    p0, p1, p2 = load(0, "export-presets.json"), load(1, "export-presets.json"), load(2, "export-presets.json")
    m1, m2 = load(1, "export-presets.gain-map.json"), load(2, "export-presets.gain-map.json")
    c1, c2 = load(1, "catalog.json"), load(2, "catalog.json")
    k1, k2 = load(1, "catalog.gain-map.json"), load(2, "catalog.gain-map.json")
    check("step 1: the choice offered and the Web preset shown as one file",
          s1["station_before"]["one_file"] == "offered" and "HDR + SDR" in s1["station_before"]["ticked"][0]["summary"])
    check("step 1: one file written, with the tmap brand",
          len(s1["files"]) == 1 and all("tmap" in f["brands"] for f in s1["files"].values()))
    check("step 1: the branch rewrote the presets' marks file: the stale id dropped, Web kept",
          m1 == {"format": 1, "ids": [web]})
    check("step 1: the branch wrote the presets file (a folder remembered), without a gain_map field",
          p1 != p0 and "gain_map" not in json.dumps(p1) and p1["presets"] == p0["presets"])
    e1 = c1.get("photo_exports", [])
    check("step 1: the catalog records the export without a gain_map field, its marks file names it",
          len(e1) == 1 and "gain_map" not in json.dumps(c1) and k1 is not None and k1.get("ids") == [e1[0]["id"]])
    check("step 2: candidate 16 opens with no error, the photograph ready, the choice hidden",
          not s2["error"] and s2["photo_ready"] and s2["station_before"]["one_file"] == "hidden"
          and not s2.get("error_after"))
    check("step 2: candidate 16 shows the Web preset as HDR",
          s2["station_before"]["ticked"][0]["summary"].startswith("AVIF · Rec.2020 PQ"))
    check("step 2: candidate 16 wrote an HDR file (no tmap brand), and said why",
          len(s2["files"]) == 1 and all("tmap" not in f["brands"] for f in s2["files"].values())
          and "both in one file" in (s2["station_after"]["result"] or ""))
    check("step 2: candidate 16 saved the presets (a second folder) and kept every preset as it was",
          p2 != p1 and p2["presets"] == p1["presets"] and len(p2.get("destinations", {})) == 2
          and all(p2["destinations"].get(k) == v for k, v in p1.get("destinations", {}).items()))
    e2 = c2.get("photo_exports", [])
    check("step 2: candidate 16 saved the catalog with both exports, the first unchanged",
          len(e2) == 2 and e2[0] == e1[0])
    check("step 2: both marks files untouched by candidate 16",
          s2["state"]["export-presets.gain-map.json"] == s1["state"]["export-presets.gain-map.json"]
          and s2["state"]["catalog.gain-map.json"] == s1["state"]["catalog.gain-map.json"] and m2 == m1 and k2 == k1)
    check("step 3: the branch shows the choice again, the Web preset as one file",
          s3["station_before"]["one_file"] == "offered" and "HDR + SDR" in s3["station_before"]["ticked"][0]["summary"]
          and not s3["error"])
    # Opening a photograph records it as the catalog's selected stack (candidate 16 did the same in step 2), so the
    # first version of this check, "nothing rewritten by opening", was too strict: it failed on `selected` alone.
    c3 = load(3, "catalog.json")
    rest2, rest3 = ({k: v for k, v in c.items() if k != "selected"} for c in (c2, c3))
    check("step 3: the harlequin's history whole (one export); opening changed only the selected stack; "
          "presets and both marks files untouched",
          s3["history_before"]["exports"] == 1 and rest3 == rest2
          and all(s3["state"][n] == s2["state"][n] for n in STATE if n != "catalog.json"))
    check("step 3: the catalog's marks file still names the one-file export",
          load(3, "catalog.gain-map.json") == k1)
    check("step 4: switch off: the choice hidden, Web shown as HDR, no error, nothing written",
          s4["station_before"]["one_file"] == "hidden" and not s4["error"]
          and s4["station_before"]["ticked"][0]["summary"].startswith("AVIF · Rec.2020 PQ")
          and s4["state"] == s3["state"])
    check("step 4: switch off shows what candidate 16 showed for the same preset",
          s4["station_before"]["ticked"] == s2["station_before"]["ticked"])
    report["checks"] = checks
    (WORK / "rt.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    print("\n".join(checks))
    print(f"ALL PASS: {all(c.startswith('PASS') for c in checks)}")


if __name__ == "__main__":
    main()
