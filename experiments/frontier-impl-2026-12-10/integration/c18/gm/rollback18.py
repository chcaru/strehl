"""Candidate 18, check E: the same roll-back with the base build candidate 17 (first argument) and the candidate
candidate 18 (second). The labels below keep candidate 17's words ("candidate 16" = the base, "candidate 17" =
the newer build); one check is changed: the base, candidate 17, offers the one-file choice and the measured step,
so it must show Web as one file and know the option.

Candidate 17, check E: the roll-back. Candidate 16's package copied over a scratch install of candidate 17's; the
rolled-back desktop starts and reads the settings candidate 17 left.

  python -I rollback17.py C16_PACKAGE C17_PACKAGE

1. A scratch install folder gets candidate 17's package (without `source`), as the install step copies it.
2. Candidate 17 from that folder, headless (scratch LOCALAPPDATA, catalog, presets, dead-end Capture settings, as in
   lane.py): opens the harlequin's copy, turns the measured step's option on (`step-offer on`), and the owner's
   presets are given with Web marked "Both in one file" (as candidate 17 writes the marks file); it exports the
   ticked Web preset once, so the catalog records a one-file export and its marks file names it.
3. The roll-back: candidate 16's package (without `source`) copied over the same folder; its two programs hashed.
4. Candidate 16 from that folder on the same workspace: it must start, open the photograph with no error, show the
   presets (Web as HDR, the choice hidden), read the Capture settings, and leave every settings file byte for byte.
5. Candidate 17's files are copied back (a re-install) and candidate 17 reads the option on and Web as one file.
"""
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lane as L  # noqa: E402

C16P, C17P = (Path(a).resolve() for a in sys.argv[1:3])
WORK = L.SCRATCH / "work" / "rollback"
INSTALL = L.SCRATCH / "work" / "rollback-install" / "Strehl"
FILES = ("catalog.json", "catalog.gain-map.json", "export-presets.json", "export-presets.gain-map.json",
         "capture.json", "capture-step-offer.json")


def install(package):
    INSTALL.mkdir(parents=True, exist_ok=True)
    for p in package.iterdir():
        if p.is_file():
            shutil.copyfile(p, INSTALL / p.name)
    return {n: L.sha(INSTALL / n)[:16] for n in ("Strehl.exe", "strehl-cli.exe")}


def hashes():
    return {n: (L.sha(WORK / n) if (WORK / n).exists() else None) for n in FILES}


def tools(snap):
    return ((snap.get("capture") or {}).get("tools") or {}).get("step_offer")


def main():
    run = L.run_copy("harlequin")
    presets = L.owner_presets()
    for p in presets["presets"]:
        p["enabled"] = p["name"] == "Web"
    web = L.preset_id(presets, "Web")
    L.workspace(WORK, [run], presets, {web})
    r, checks = {}, []

    def check(label, ok):
        checks.append(f"{'PASS' if ok else 'FAIL'}  {label}")

    r["install_c17"] = install(C17P)
    before = {p.name for p in run.iterdir()}
    d = L.Desk(INSTALL / "Strehl.exe", WORK, "c17-first")
    try:
        snap = d.launch(run)
        code, out, err = d.ctl("step-offer", "on")
        r["c17_step_offer_on"] = code
        st = d.export_ticked()[1]
        r["c17_export"] = st.get("result")
        r["c17_station"] = d.snapshot()["export_capabilities"]["station"]["ticked"][0]["summary"]
    finally:
        r["c17_close"] = d.close()
    for p in L.new_files(run, before):
        p.unlink()
    r["after_c17"] = hashes()
    offer = json.loads((WORK / "capture-step-offer.json").read_text(encoding="utf-8"))
    check("candidate 17 wrote the option on", r["c17_step_offer_on"] == 0 and offer.get("offer") is True)
    check("candidate 17 recorded a one-file export", (WORK / "catalog.gain-map.json").exists())

    r["install_c16"] = install(C16P)
    check("the rolled-back folder holds candidate 16's programs",
          r["install_c16"] == {n: L.sha(C16P / n)[:16] for n in ("Strehl.exe", "strehl-cli.exe")})
    d = L.Desk(INSTALL / "Strehl.exe", WORK, "c16-after")
    try:
        snap = d.launch(run)
        r["c16"] = {"error": snap.get("error"), "photo_ready": snap.get("photo_ready"),
                    "one_file": snap["export_capabilities"]["station"].get("one_file"),
                    "web": snap["export_capabilities"]["station"]["ticked"][0]["summary"],
                    "history": len((snap.get("photo_history") or {}).get("exports") or []),
                    "capture_settings": ((snap.get("capture") or {}).get("settings_path")),
                    "step_offer_key": tools(snap) is not None, "version": snap.get("version")}
    finally:
        r["c16_close"] = d.close()
    r["after_c16"] = hashes()
    check("candidate 16 starts from the rolled-back folder and opens the photograph with no error",
          not r["c16"]["error"] and r["c16"]["photo_ready"] and "process" in r["c16_close"] and "gone" in r["c16_close"])
    # Candidate 18: the base is candidate 17, which offers the choice; it must show what the newer build left.
    check("the base build shows Web as one file, the choice offered, the one-file export in the history",
          r["c16"]["one_file"] == "offered" and "HDR + SDR" in r["c16"]["web"] and r["c16"]["history"] == 1
          and r["c16"]["step_offer_key"])
    unchanged = [n for n in FILES if n != "catalog.json" and r["after_c16"][n] != r["after_c17"][n]]
    c17cat = json.loads((WORK / "catalog.json").read_text(encoding="utf-8"))
    r["catalog_changed"] = r["after_c16"]["catalog.json"] != r["after_c17"]["catalog.json"]
    check(f"candidate 16 left the presets, both marks files, the Capture settings and the option's file byte for "
          f"byte (changed: {unchanged})", not unchanged)
    check("the catalog still records the export", len(c17cat.get("photo_exports", [])) == 1)

    r["reinstall_c17"] = install(C17P)
    d = L.Desk(INSTALL / "Strehl.exe", WORK, "c17-again")
    try:
        snap = d.launch(run)
        r["c17_again"] = {"error": snap.get("error"), "step_offer": tools(snap),
                          "web": snap["export_capabilities"]["station"]["ticked"][0]["summary"]}
    finally:
        r["c17_again_close"] = d.close()
    check("candidate 17 again: the option on, Web as one file, no error",
          not r["c17_again"]["error"] and (r["c17_again"]["step_offer"] or {}).get("on") is True
          and "HDR + SDR" in r["c17_again"]["web"])
    r["checks"] = checks
    (WORK / "rollback.json").write_text(json.dumps(r, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in r.items() if k != "checks"}, indent=1))
    print("\n".join(checks))
    print(f"ALL PASS: {all(c.startswith('PASS') for c in checks)}")


if __name__ == "__main__":
    main()
