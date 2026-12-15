"""Review of lane avif-exif: headless Edge screenshots of AVIF files, compared pairwise.

  python -I edge.py WORK OLD NEW [OLD NEW ...]

WORK: a fresh scratch folder (profile, pages, shots). For each pair: the whole picture scaled to 1200 px
wide, and the top-left 1000 x 700 at natural size. Edge runs with a scratch profile, no network
(host resolver maps every name to nothing), no extensions, no first-run. Prints one JSON line per pair
with whether each pair of shots is pixel-identical, and the share of differing pixels.
"""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"


def shot(work, name, html, size):
    page = work / f"{name}.html"
    page.write_text(html, encoding="utf-8")
    png = work / f"{name}.png"
    cmd = [EDGE, "--headless=new", f"--user-data-dir={work / 'profile'}", "--no-first-run",
           "--disable-extensions", "--host-resolver-rules=MAP * ~NOTFOUND", "--allow-file-access-from-files",
           "--hide-scrollbars", "--force-device-scale-factor=1", f"--window-size={size}",
           "--virtual-time-budget=15000", f"--screenshot={png}", page.as_uri()]
    subprocess.run(cmd, capture_output=True, timeout=180)
    return png


def pages(src):
    uri = Path(src).resolve().as_uri()
    whole = (f'<html><body style="margin:0;background:#000"><img src="{uri}" style="width:1200px;'
             f'display:block"></body></html>')
    corner = (f'<html><body style="margin:0;background:#000"><div style="width:1000px;height:700px;'
              f'overflow:hidden"><img src="{uri}" style="display:block"></div></body></html>')
    return [("whole", whole, "1200,900"), ("corner", corner, "1000,700")]


def compare(a, b):
    x, y = np.asarray(Image.open(a).convert("RGBA")), np.asarray(Image.open(b).convert("RGBA"))
    if x.shape != y.shape:
        return {"identical": False, "shapes": [list(x.shape), list(y.shape)]}
    diff = np.any(x != y, axis=2)
    return {"identical": bool(not diff.any()), "share_differing": float(diff.mean()),
            "sha": [hashlib.sha256(x.tobytes()).hexdigest()[:12], hashlib.sha256(y.tobytes()).hexdigest()[:12]],
            "not_blank": bool(x[..., :3].std() > 1.0)}


def main():
    work = Path(sys.argv[1]).resolve()
    work.mkdir()
    files = sys.argv[2:]
    for i in range(0, len(files), 2):
        old, new = files[i], files[i + 1]
        r = {"old": old, "new": new}
        for view, _, _ in pages(old):
            pass
        for (view, html_o, size), (_, html_n, _) in zip(pages(old), pages(new)):
            a = shot(work, f"p{i // 2}-{view}-old", html_o, size)
            b = shot(work, f"p{i // 2}-{view}-new", html_n, size)
            r[view] = compare(a, b) if a.exists() and b.exists() else "no screenshot"
        print(json.dumps(r), flush=True)


if __name__ == "__main__":
    main()
