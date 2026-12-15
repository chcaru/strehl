"""Lane avif-exif: does Edge show the new file as it shows the old one? Headless Microsoft Edge, local
files, a fresh profile in scratch, network closed (proxy to a dead port), device scale 1 (the method of
the site-sdr review's rv_edge.py). For each pair, two pages per file: the whole picture scaled to
1400 px wide, and its top-left corner at natural size (1200 x 800). The screenshots of OLD and NEW must
be equal pixel for pixel. Control: a copy of NEW cut to half its length must give a different shot.
Every Edge process started here is stopped by its profile path.

  python -I edge.py OUT OLD NEW [OLD NEW ...]
"""
import hashlib
import json
import pathlib
import subprocess
import sys

import numpy as np
from PIL import Image

EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"


def shoot(profile, page, png, w, h):
    args = [EDGE, "--headless=new", f"--user-data-dir={profile}", "--no-first-run",
            "--no-default-browser-check", "--disable-background-networking", "--disable-sync",
            "--disable-component-update", "--disable-extensions", "--proxy-server=127.0.0.1:9",
            "--proxy-bypass-list=<-loopback>", "--force-device-scale-factor=1", "--hide-scrollbars",
            "--allow-file-access-from-files", "--virtual-time-budget=20000", f"--window-size={w},{h}",
            f"--screenshot={png}", page.resolve().as_uri()]
    proc = subprocess.Popen(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    try:
        proc.communicate(timeout=180)
        rc = proc.returncode
    except subprocess.TimeoutExpired:
        subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"], capture_output=True)
        rc = -1
    tag = str(profile).replace("\\", "\\\\")
    r = subprocess.run(["powershell", "-NoProfile", "-Command",
                        "Get-CimInstance Win32_Process -Filter \"Name='msedge.exe'\" | Where-Object { "
                        f"$_.CommandLine -like '*{pathlib.Path(profile).name}*' }} | "
                        "ForEach-Object { $_.ProcessId }"], capture_output=True, text=True)
    for pid in r.stdout.split():
        subprocess.run(["taskkill", "/PID", pid, "/F"], capture_output=True)
    return rc, r.stdout.split()


def shots(out, profile, label, avif):
    res = {}
    for view, style, w, h in (("whole", "width:1400px", 1400, 1000), ("corner", "", 1200, 800)):
        page = out / f"{label}-{view}.html"
        page.write_text("<!doctype html><html><body style=\"margin:0;background:#808080\">"
                        f"<img src=\"{pathlib.Path(avif).resolve().as_uri()}\" style=\"display:block;{style}\">"
                        "</body></html>", encoding="utf-8")
        png = out / f"{label}-{view}.png"
        rc, left = shoot(profile, page, png, w, h)
        px = np.asarray(Image.open(png).convert("RGB"))
        res[view] = {"exit": rc, "left": left, "px": px,
                     "sha": hashlib.sha256(px.tobytes()).hexdigest()[:16],
                     "grey_share": float((px == 128).all(axis=2).mean())}
    return res


def main():
    out = pathlib.Path(sys.argv[1]).resolve()
    out.mkdir(parents=True, exist_ok=True)
    profile = out / "edge-profile-avif-exif"
    files = sys.argv[2:]
    rows = []
    for i in range(0, len(files), 2):
        old, new = files[i], files[i + 1]
        a = shots(out, profile, f"p{i // 2}-old", old)
        b = shots(out, profile, f"p{i // 2}-new", new)
        row = {"old": old, "new": new}
        for view in ("whole", "corner"):
            row[view] = {"equal": bool(np.array_equal(a[view]["px"], b[view]["px"])),
                         "sha_old": a[view]["sha"], "sha_new": b[view]["sha"],
                         "grey_share_new": b[view]["grey_share"],
                         "edge_exit": [a[view]["exit"], b[view]["exit"]]}
        if i == 0:
            cut = out / "control-cut.avif"
            data = pathlib.Path(new).read_bytes()
            cut.write_bytes(data[:len(data) // 2])
            c = shots(out, profile, "control-cut", cut)
            row["control: half file differs"] = {
                v: bool(not np.array_equal(c[v]["px"], b[v]["px"])) for v in ("whole", "corner")}
        rows.append(row)
        print(json.dumps(row), flush=True)
    (out / "edge.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
