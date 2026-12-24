"""Give a master of this lane the display baseline (black, white, contrast) of its control, so that `develop` shows
both through one transform.    python -B samebase.py <arm master> <control master>"""
import sys
import tifffile
arm, control = sys.argv[1:3]
assert 'tb3-engine-ports' in arm
new = tifffile.tiffcomment(control)
print('was', tifffile.tiffcomment(arm).splitlines()[-1])
tifffile.tiffcomment(arm, new)
print('now', tifffile.tiffcomment(arm).splitlines()[-1])
