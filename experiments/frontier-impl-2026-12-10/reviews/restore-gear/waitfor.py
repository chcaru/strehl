"""Wait in the foreground (at most `limit` s) until `pattern` appears in `file` or process `pid` ends; print the
file's last lines. Called again if the work is not done.

  python waitfor.py <file> <pattern> <pid> [limit]
"""
import os
import pathlib
import subprocess
import sys
import time

f, pat, pid = pathlib.Path(sys.argv[1]), sys.argv[2], sys.argv[3]
limit = float(sys.argv[4]) if len(sys.argv) > 4 else 540
t0 = time.time()


def alive():
    r = subprocess.run(['tasklist', '/FI', 'PID eq %s' % pid, '/NH'], capture_output=True, text=True)
    return pid in r.stdout


while time.time() - t0 < limit:
    text = f.read_text(errors='replace') if f.exists() else ''
    if pat in text or not alive():
        break
    time.sleep(15)
text = f.read_text(errors='replace') if f.exists() else ''
print('\n'.join(text.splitlines()[-4:]))
print('done' if (pat in text or not alive()) else 'still running', round(time.time() - t0), 's')
