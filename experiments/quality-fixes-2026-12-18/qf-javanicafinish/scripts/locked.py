"""Runs one command under the render lock (render.py's own acquire and release), for raw-reading and full-master programs.

    python locked.py <tag> <needed GB> <log file> <command> [<argument> ...]
"""
import pathlib
import subprocess
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import render as R  # noqa: E402

t = R.acquire(sys.argv[1], float(sys.argv[2]))
try:
    with open(sys.argv[3], 'w', encoding='utf-8') as f:
        rc = subprocess.run(sys.argv[4:], stdout=f, stderr=subprocess.STDOUT).returncode
finally:
    R.release(t)
R.note('%s locked run exit %d: %s' % (sys.argv[1], rc, pathlib.Path(sys.argv[-1] if len(sys.argv) < 6 else sys.argv[5] if sys.argv[5] != '-I' else sys.argv[6]).name))
print(open(sys.argv[3], encoding='utf-8').read())
sys.exit(rc)
