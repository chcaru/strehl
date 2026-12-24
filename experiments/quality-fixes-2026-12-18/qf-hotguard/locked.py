"""Runs one heavy command under the render lock (render.py's own queue, lock and memory watchdog), below normal priority.

    python locked.py <tag> <GB needed to start> <command> [arguments ...]"""
import os
import pathlib
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import render as R

tag, need, cmd = sys.argv[1], float(sys.argv[2]), sys.argv[3:]
log = R.WORK / (tag + '.log')
t = R.acquire(tag, need)
try:
    R.note('%s start' % tag)
    rc, stopped, low, peak = R.run_watched(cmd, dict(os.environ), log)
finally:
    R.release(t)
R.note('%s exit %d %s lowest-available-gb %s peak-private-gb %.1f' % (tag, rc, stopped, low, peak))
sys.exit(rc)
