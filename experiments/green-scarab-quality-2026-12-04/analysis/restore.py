"""Restore chosen frames of a run to a scratch folder as ARW.

usage: restore.py <run_dir> <out_dir> <frame> [<frame> ...]   (frame numbers, or a-b ranges)
"""
import os
import subprocess
import sys

run, out = sys.argv[1], sys.argv[2]
tool = os.path.expandvars(r"%LOCALAPPDATA%\StrehlCaptureReceiver\strehl-raw-archive.exe")
os.makedirs(out, exist_ok=True)
frames = []
for t in sys.argv[3:]:
    if "-" in t:
        a, b = t.split("-")
        frames += list(range(int(a), int(b) + 1))
    else:
        frames.append(int(t))
for f in frames:
    name = f"frame-{f:06d}.ARW"
    if os.path.exists(os.path.join(out, name)):
        continue
    r = subprocess.run([tool, "restore", os.path.join(run, name + ".straw"), "--output-dir", out],
                       capture_output=True, text=True)
    if r.returncode != 0:
        print("FAILED", name, r.stdout[-300:], r.stderr[-300:])
print("restored", len(frames), "to", out)
