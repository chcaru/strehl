"""Run strehl-control.py against the c19 package with everything in scratch.

python -I ctl.py [helper args...]   (e.g. --session-file X launch --open-run DIR --catalog C)
Strips STREHL_*, sets LOCALAPPDATA to scratch. Adds --capture-settings to launch/screenshot.
Refuses while quiet.flag exists. Prints the helper's stdout, stderr and exit code.
"""
import os
import pathlib
import subprocess
import sys

EXE = r"C:\strehl-scratch\impl\integration\c19\package\Strehl.exe"
CTL = r"C:\strehl-scratch\impl\wt\qh-review-ux\scripts\strehl-control.py"
S = pathlib.Path(r"C:\strehl-scratch\impl\qh-review-ux")
if pathlib.Path(r"C:\strehl-scratch\impl\locks\quiet.flag").exists():
    print("quiet.flag present")
    sys.exit(99)
local = S / "local"
(local / "Strehl").mkdir(parents=True, exist_ok=True)
env = {k: v for k, v in os.environ.items() if not k.startswith("STREHL_")}
env["LOCALAPPDATA"] = str(local)
env["XDG_STATE_HOME"] = str(local)
args = sys.argv[1:]
for verb in ("launch", "screenshot"):
    if verb in args:
        i = args.index(verb) + 1
        args[i:i] = ["--capture-settings", str(S / "settings" / "capture.json")]
r = subprocess.run([sys.executable, "-I", CTL, "--exe", EXE, *args], capture_output=True, text=True, env=env)
print(r.stdout)
print(r.stderr[-2000:], file=sys.stderr)
print("exit", r.returncode)
sys.exit(r.returncode)
