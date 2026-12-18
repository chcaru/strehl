"""Camera settings that change the RAW, read from the first RAW of every stack in a capture library
(qh-capture, lead 5). Read-only on the library: each `frame-000001.ARW.straw` is restored into a
scratch folder, read with ExifTool, and deleted.

Usage: python -I settings_census.py <library> <archive_tool> <scratch_dir> <out.tsv>
"""
import json
import subprocess
import sys
from pathlib import Path

lib, tool, scratch, out = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3]), Path(sys.argv[4])
TAGS = ["SonyRawFileType", "BitsPerSample", "Compression", "LongExposureNoiseReduction",
        "HighISONoiseReduction", "ImageStabilization", "ElectronicFrontCurtainShutter",
        "VignettingCorrection", "ChromaticAberrationCorrection", "DistortionCorrectionSetting",
        "DynamicRangeOptimizer", "MultiFrameNoiseReduction", "ReleaseMode2", "SequenceLength",
        "ExposureTime", "ISO", "FNumber", "ColorTemperature", "WB_RGGBLevels", "ShutterCount",
        "LensModel", "FocusDistance2", "WhiteLevel", "BlackLevel"]
scratch.mkdir(parents=True, exist_ok=True)
rows = []
for d in sorted(lib.iterdir()):
    f = d / "frame-000001.ARW.straw"
    if not f.is_file():
        continue
    r = subprocess.run([tool, "restore", str(f), "--output-dir", str(scratch)], capture_output=True, text=True)
    if r.returncode != 0:
        rows.append({"stack": d.name, "error": r.stderr.strip()[:200]})
        continue
    raw = scratch / "frame-000001.ARW"
    j = subprocess.run(["exiftool", "-j", "-n"] + [f"-{t}" for t in TAGS] + [str(raw)],
                       capture_output=True, text=True)
    raw.unlink()
    rec = json.loads(j.stdout)[0] if j.returncode == 0 else {}
    rec.pop("SourceFile", None)
    rec["stack"] = d.name
    rows.append(rec)
    print(d.name, {k: rec.get(k) for k in ("ExposureTime", "ISO", "LongExposureNoiseReduction",
                                            "ImageStabilization", "ElectronicFrontCurtainShutter",
                                            "BitsPerSample", "ShutterCount")}, flush=True)
cols = ["stack"] + TAGS + ["error"]
with out.open("w", encoding="utf-8", newline="\n") as fh:
    fh.write("\t".join(cols) + "\n")
    for rec in rows:
        fh.write("\t".join(str(rec.get(c, "")) for c in cols) + "\n")
print("rows", len(rows), "->", out)
