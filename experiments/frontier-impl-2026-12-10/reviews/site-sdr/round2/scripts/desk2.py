"""Round 2 review of site-sdr: two more real batches from the packaged candidate 13 (method of desk.py).

batch 5: HDR, SDR and "SDR sharp" (the SDR preset with the owner's Web output sharpening) in one batch.
batch 6: HDR and "SDR sharp" only.
The exposure in the run's edits file is set back to 0 first (batch 4 left it at +0.3).

  python -I desk2.py WORK
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import desk  # noqa: E402

SHARP = dict(desk.SDR_SETTINGS, sharpen={"amount": 0.5, "radius_px": 0.8, "threshold": 0.016})


def presets(work, ticks):
    lib = {"version": 1, "template": "{subject}-{view}-{preset}", "presets": [
        {"id": desk.HDR, "name": "HDR", "enabled": "HDR" in ticks,
         "output": {"kind": "image", "settings": desk.HDR_SETTINGS, "copyright": False, "description": False}},
        {"id": desk.SDR, "name": "SDR", "enabled": "SDR" in ticks,
         "output": {"kind": "image", "settings": desk.SDR_SETTINGS, "copyright": False, "description": False}},
        {"id": "%032x" % 3, "name": "SDR sharp", "enabled": "SDR sharp" in ticks,
         "output": {"kind": "image", "settings": SHARP, "copyright": False, "description": False}}]}
    path = desk.state(work) / "export-presets.json"
    old = json.loads(path.read_text(encoding="utf-8"))
    lib["destinations"] = old.get("destinations", {})
    lib["names"] = old.get("names", {})
    path.write_text(json.dumps(lib, indent=1), encoding="utf-8")


def main():
    work = Path(sys.argv[1]).resolve()
    edits = work / "run" / "result.strehl-edits.json"
    data = json.loads(edits.read_text(encoding="utf-8"))
    data["global"]["exposure"] = 0.0
    edits.write_text(json.dumps(data, indent=2), encoding="utf-8")
    desk.write_presets = lambda w, h, s: None  # presets are written here instead
    for label, ticks in (("batch5", ("HDR", "SDR", "SDR sharp")), ("batch6", ("HDR", "SDR sharp"))):
        presets(work, ticks)
        result = desk.batch(work, label, True, True)
        (work / f"report-{label}.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
        print(label, json.dumps(result["export_ticked"]), result["close"], flush=True)
        for e in result["exports"][-3:]:
            print("  ", e["version"][:8], Path(e["path"]).name, e["bytes"], e["hdr"])


if __name__ == "__main__":
    main()
