"""Review of lane d6-gainmap round 5 (282c0711f..743e5660b): the fixes, driven through the control interface.

usage: python -I r5.py NEW_EXE C10_EXE WORK STEP [STEP ...]
steps: setup | batch-on | off-nomark | c10-hdr | rule56

Scratch LOCALAPPDATA, a catalog and presets made here (one Saved record on a scratch copy of the harlequin's run; the
owner's catalog and presets are not read), a dead-end capture settings file; STREHL_* stripped; STREHL_GAIN_MAP=on
only where a step says so.
"""
import json
import shutil
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from rdesk import Desk, catalog_exports, setup, sha, text  # noqa: E402

WEB = "%032x" % 1
WEB_SDR = "%032x" % 5
FULL = "%032x" % 6
FULL_SDR = "%032x" % 7
WEB_S = {"format": "avif", "color_space": "rec2020", "hdr": True, "quality": 100, "speed": 0,
         "resize": {"long_edge": 2546, "filter": "mitchell"}, "sharpen": {"amount": 0.5, "radius_px": 0.8, "threshold": 0.016}}
FULL_S = {"format": "avif", "color_space": "rec2020", "hdr": True, "quality": 100, "speed": 6}


def preset(pid, name, s, enabled=True):
    return {"id": pid, "name": name, "enabled": enabled,
            "output": {"kind": "image", "settings": s, "copyright": False, "description": False}}


def presets(work, entries, marked):
    (work / "export-presets.json").write_text(json.dumps(
        {"version": 1, "template": "{subject}-{view}-{preset}", "presets": entries}, indent=1), encoding="utf-8")
    m = work / "export-presets.gain-map.json"
    m.unlink(missing_ok=True)
    if marked:
        m.write_text(json.dumps({"format": 1, "ids": marked}), encoding="utf-8")


def batch(d, timeout=1800):
    snap = d.snapshot()
    dest = Path(snap["export_capabilities"]["destination"]) if snap["export_capabilities"].get("destination") else None
    before = set(dest.glob("*")) if dest and dest.exists() else set()
    code, out, err = d.ctl("export-ticked", timeout=120)
    t0 = time.monotonic()
    while True:
        st = d.snapshot()["export_capabilities"]["station"]
        if not st["running"] and (st.get("result") or st.get("error")):
            break
        assert time.monotonic() - t0 < timeout, "batch never finished"
        time.sleep(2)
    dest = Path(d.snapshot()["export_capabilities"]["destination"])
    new = sorted(p for p in dest.glob("*") if p not in before and p.is_file())
    return {"exit": code, "reply": out[-300:], "station": st, "files": [(p.name, p.stat().st_size, sha(p)) for p in new],
            "folder": str(dest)}


def main():
    new, c10, work = (Path(a).resolve() for a in sys.argv[1:4])
    steps = sys.argv[4:]
    rep = {}
    if "setup" in steps:
        setup(work, work / "run")
    if "batch-on" in steps:
        presets(work, [preset(WEB, "Web", WEB_S), preset(WEB_SDR, "WebSDR", {**WEB_S, "color_space": "srgb", "hdr": False}),
                       preset(FULL, "Full", FULL_S), preset(FULL_SDR, "FullSDR", {**FULL_S, "color_space": "srgb", "hdr": False})],
                [WEB, FULL])
        d = Desk(new, work, True, "batch-on").launch()
        r = batch(d)
        r["close"] = d.close()
        r["catalog_marks"] = text(work / "catalog.gain-map.json")
        r["presets_mention_gain_map"] = "gain_map" in text(work / "export-presets.json")
        r["catalog_mentions_gain_map"] = "gain_map" in text(work / "catalog.json")
        rep["batch-on"] = r
    if "off-nomark" in steps:
        presets(work, [preset(WEB, "Web", WEB_S)], [])
        r = {}
        for i in (1, 2):
            d = Desk(new, work, False, f"off-nomark-{i}").launch()
            r[f"run{i}"] = batch(d)
            r[f"run{i}"]["close"] = d.close()
        r["marks_files"] = [p.name for p in work.glob("*gain-map*")]
        d = Desk(new, work, False, "off-agent").launch()
        code, reply, path = d.export("off-agent-hdr", format="avif", hdr=True, quality=90, speed=10)
        r["agent_hdr"] = [code, sha(path) if path else None]
        r["close_agent"] = d.close()
        rep["off-nomark"] = r
    if "c10-hdr" in steps:
        d = Desk(c10, work, False, "c10-agent").launch()
        r = {}
        for i in (1, 2):
            code, reply, path = d.export(f"c10-agent-hdr-{i}", format="avif", hdr=True, quality=90, speed=10)
            r[f"hdr{i}"] = [code, sha(path) if path else None]
        r["close"] = d.close()
        rep["c10-hdr"] = r
    if "rule56" in steps:
        base = work / "r56-base"
        base.mkdir(exist_ok=True)
        for n in ("catalog.json", "catalog.gain-map.json", "export-presets.json", "export-presets.gain-map.json"):
            if (work / n).exists():
                shutil.copyfile(work / n, base / n)
        ids = json.loads((base / "catalog.gain-map.json").read_text())["ids"] if (base / "catalog.gain-map.json").exists() else []
        cases = {
            "extra-top": {"format": 1, "ids": ids, "labels": {"from": "a newer build"}},
            "extra-nested": {"format": 1, "ids": ids, "labels": {"a": {"b": [1, 2, {"c": None}]}}},
            "unknown-inside-an-entry": {"format": 1, "ids": [{"id": i, "note": "newer"} for i in ids]},
            "newer-format-known-fields": {"format": 2, "ids": ids},
        }
        for case, content in cases.items():
            for n in ("catalog.json", "catalog.gain-map.json", "export-presets.json", "export-presets.gain-map.json"):
                (work / n).unlink(missing_ok=True)
                if (base / n).exists():
                    shutil.copyfile(base / n, work / n)
            raw = json.dumps(content, indent=1).encode()
            (work / "catalog.gain-map.json").write_bytes(raw)
            n_exp = len(catalog_exports(work))
            d = Desk(new, work, True, f"r56-{case}").launch()
            code, reply, path = d.export(f"r56-{case}", format="avif", hdr=True, gain_map=True, quality=90, speed=10)
            r = {"export": [code, json.dumps(reply)[:250]], "close": d.close()}
            after = (work / "catalog.gain-map.json").read_bytes() if (work / "catalog.gain-map.json").exists() else b""
            r["unchanged"] = after == raw
            try:
                aj = json.loads(after)
                r["after_keys"] = sorted(aj)
                r["labels_kept"] = aj.get("labels") == content.get("labels")
                r["ids_after"] = len(aj.get("ids", []))
            except Exception as e:  # noqa: BLE001
                r["after_parse"] = str(e)
            r["exports_before_after"] = [n_exp, len(catalog_exports(work))]
            rep.setdefault("rule56", {})[case] = r
            print(case, json.dumps(r)[:500], flush=True)
        for n in ("catalog.json", "catalog.gain-map.json", "export-presets.json", "export-presets.gain-map.json"):
            (work / n).unlink(missing_ok=True)
            if (base / n).exists():
                shutil.copyfile(base / n, work / n)
    out = work / f"r5-{'-'.join(steps)}.json"
    out.write_text(json.dumps(rep, indent=2), encoding="utf-8")
    print(json.dumps(rep, indent=1)[:6000])


if __name__ == "__main__":
    main()
