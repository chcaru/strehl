"""Lane gain-map-on: the Export station drawn offscreen (the helper's `screenshot`), one desktop at a time.

usage: python -I shots.py C16_EXE BRANCH_EXE OUT_PICTURES

Workspaces (the owner's presets copied, Web, HDR, Print and an sRGB twin of Web ticked; the harlequin's run copy):
  c16-marked     candidate 16, unset; Web marked "Both in one file"
  off-marked     this branch, STREHL_GAIN_MAP=off; the same marks
  on-marked      this branch, unset (on); the same marks
  on-plain       this branch, unset (on); no marks file
  c16-plain      candidate 16, unset; no marks file
Compares c16-marked with off-marked, and c16-plain with on-plain outside the inspector's Range rows, pixel for
pixel; writes full screenshots to scratch and native 340 x 400 crops of the inspector to OUT_PICTURES.
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lane as L  # noqa: E402

C16, BRANCH = (Path(a).resolve() for a in sys.argv[1:3])
OUT = Path(sys.argv[3]).resolve()
WORK = L.SCRATCH / "work" / "shots"
CROP = (1340, 560, 340, 400)  # x, y, w, h: the inspector from the Web preset's Format row past its Range line
INSPECTOR = (1332, 43)  # the inspector column (x from 1332, below the top bar): what the choice can change. The
# first comparison over the whole window also found the canvas picture still drawing (x 1086 to 1245) and the top
# bar's status line ("Rig offline" or a folder message): timing, not the choice.
CASES = [("c16-marked", C16, None, True), ("off-marked", BRANCH, "off", True), ("on-marked", BRANCH, None, True),
         ("on-plain", BRANCH, None, False), ("c16-plain", C16, None, False)]


def main():
    WORK.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    run = L.run_copy("harlequin")
    pngs, lines = {}, []
    for name, exe, gain_map, marked in CASES:
        work = WORK / name
        if "--compare-only" in sys.argv:  # screenshots already taken; compare again
            pngs[name] = np.asarray(Image.open(work / "pictures" / f"{name}.png").convert("RGB"))
            x, y, w, h = CROP
            Image.fromarray(pngs[name][y:y + h, x:x + w]).save(OUT / f"station-{name}-x{x}-y{y}-s{w}x{h}.png")
            continue
        L.quiet_wait()
        presets = L.owner_presets()
        L.workspace(work, [run], presets, {L.preset_id(presets, "Web")} if marked else None)
        before = L.state_files(work)
        png = work / "pictures" / f"{name}.png"
        code, tail = L.Desk(exe, work, name, gain_map).screenshot(run, png, work / "catalog.json")
        after = L.state_files(work)
        lines.append(f"{name}: exe {L.sha(exe)[:16]} STREHL_GAIN_MAP={gain_map} screenshot exit {code}; "
                     f"marks files unchanged {before['export-presets.gain-map.json'] == after['export-presets.gain-map.json'] and before['catalog.gain-map.json'] == after['catalog.gain-map.json']}")
        if code == 0 and png.exists():
            pngs[name] = np.asarray(Image.open(png).convert("RGB"))
            x, y, w, h = CROP
            Image.fromarray(pngs[name][y:y + h, x:x + w]).save(OUT / f"station-{name}-x{x}-y{y}-s{w}x{h}.png")
        else:
            lines.append(f"  {tail}")
    for a, b in (("c16-marked", "off-marked"), ("c16-plain", "off-marked"), ("c16-plain", "on-plain"),
                 ("on-plain", "on-marked"), ("c16-marked", "c16-plain")):
        if a in pngs and b in pngs and pngs[a].shape == pngs[b].shape:
            for label, (x0, y0) in (("whole window", (0, 0)), ("inspector", INSPECTOR)):
                diff = np.any(pngs[a][y0:, x0:] != pngs[b][y0:, x0:], axis=2)
                ys, xs = np.nonzero(diff)
                box = (int(xs.min()) + x0, int(ys.min()) + y0, int(xs.max()) + x0, int(ys.max()) + y0) \
                    if len(xs) else None
                lines.append(f"{a} vs {b}, {label}: {int(diff.sum())} pixels differ; bounding box {box}")
        else:
            lines.append(f"{a} vs {b}: not compared")
    text = "\n".join(lines) + "\n"
    (WORK / "shots.txt").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
