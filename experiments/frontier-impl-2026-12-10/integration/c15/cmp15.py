"""Candidate 15 (cmp14.py; MODE `differ` added for the control): compare two export batches file by file (integration).

usage: python -I cmp14.py OLD_RUN NEW_RUN MODE
MODE `same`: every file must equal OLD's, the export time aside (the old file takes the new file's
  19-character Exif DateTime before hashing; for PNG/JPEG/TIFF a pixel comparison is the fallback).
MODE `merged`: AVIF files must be OLD with only the Exif item's extents merged (the reviewer's heif.py compare
  --date-from-new, ALL true), 8 bytes smaller; JPEG, PNG and TIFF as in `same`.
MODE `differ`: the control; reports how many files differ beyond the export time (exit 0 when any does).
For every AVIF, also ffmpeg 8.1.1's verdict on OLD and NEW (exit code of a one-frame decode to null).
One JSON line per file; exit 0 when every file holds.
"""
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

HEIF = r"C:\strehl-scratch\impl\wt\integration\experiments\frontier-impl-2026-12-10\reviews\avif-exif\heif.py"
DATE = re.compile(rb"\d{4}:\d\d:\d\d \d\d:\d\d:\d\d")


def sha(b):
    return hashlib.sha256(b).hexdigest()[:16]


def swapped(old, new):
    a, b = DATE.findall(old), DATE.findall(new)
    if not a or not b or len(set(a)) != 1 or len(set(b)) != 1:
        return old
    return old.replace(a[0], b[0])


def pixels(p):
    try:
        if p.suffix.lower() in (".tif", ".tiff"):
            import tifffile
            return sha(tifffile.imread(str(p)).tobytes())
        from PIL import Image
        with Image.open(p) as im:
            return sha(im.tobytes())
    except Exception as e:  # noqa: BLE001
        return f"unreadable: {e}"


def ffmpeg(p):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-frames:v", "1", "-f", "null", "-"],
                       capture_output=True, text=True)
    return r.returncode, (r.stderr.strip().splitlines() or [""])[-1][:120]


def main():
    old_run, new_run, mode = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
    names = sorted(p.name for p in new_run.iterdir()
                   if p.is_file() and p.name.startswith("run-result-"))
    ok_all = True
    differing = 0
    for name in names:
        o, n = old_run / name, new_run / name
        ob, nb = o.read_bytes(), n.read_bytes()
        row = {"file": name, "size_old": len(ob), "size_new": len(nb), "size_difference": len(nb) - len(ob)}
        if ob == nb:
            row["verdict"] = "identical"
        elif swapped(ob, nb) == nb:
            row["verdict"] = "identical bar the export time"
        elif name.endswith(".avif") and mode == "merged":
            r = subprocess.run([sys.executable, "-I", HEIF, "compare", str(o), str(n), "--date-from-new"],
                               capture_output=True, text=True)
            try:
                c = json.loads(r.stdout.strip().splitlines()[0])
            except Exception:  # noqa: BLE001
                c = {"ALL": False, "raw": r.stdout[-200:]}
            row["verdict"] = ("the Exif item merged into one extent" if c.get("ALL") else "DIFFERENT")
            row["extents"] = [c.get("extents_old"), c.get("extents_new")]
            row["only_iloc"] = c.get("meta_children_differing")
        elif not name.endswith(".avif"):
            po, pn = pixels(o), pixels(n)
            row["verdict"] = "same pixels and size" if po == pn and len(ob) == len(nb) else "DIFFERENT"
            row["pixels"] = [po, pn]
        else:
            row["verdict"] = "DIFFERENT"
        if name.endswith(".avif"):
            row["ffmpeg_old"], row["ffmpeg_new"] = ffmpeg(o), ffmpeg(n)
        good = row["verdict"] != "DIFFERENT"
        if mode == "differ":
            row["differs"] = not good
            good = True
        if mode == "merged" and name.endswith(".avif") and row["verdict"] == "the Exif item merged into one extent":
            good = good and row["size_difference"] == -8
        ok_all = ok_all and good
        if row.get("differs"):
            differing += 1
        print(json.dumps(row), flush=True)
    if mode == "differ":
        rows = differing
        print(json.dumps({"files": len(names), "differing": rows}))
        sys.exit(0 if rows else 1)
    print(json.dumps({"files": len(names), "ALL": ok_all}))
    sys.exit(0 if ok_all else 1)


if __name__ == "__main__":
    main()
