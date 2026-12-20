"""qf-step34: side-by-side native crops of the arms at the places of places.txt, through the review's rv.py (one
fixed display transform per file, the same for every panel).

    python -I crops.py <spec file> <out dir>

Spec lines: <name> <T> <x> <y> <size> <zoom> <scale> <panel> [<panel> ...]
  scale 1 for masters and HDR files (full size); for a Web file the origin is multiplied by <scale>
  (2546 / 9504) and the size is used as given (Web pixels). Each panel is a master.tiff or a decoded .npy.
"""
import pathlib
import subprocess
import sys

RV = str(pathlib.Path(__file__).with_name('rv.py'))
spec, out = sys.argv[1], pathlib.Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
for line in open(spec, encoding='utf-8'):
    line = line.split('#', 1)[0].strip()
    if not line:
        continue
    f = line.split()
    name, t, x, y, s, z, sc = f[0], f[1], int(f[2]), int(f[3]), int(f[4]), int(f[5]), float(f[6])
    xs, ys = int(round(x * sc)), int(round(y * sc))
    png = out / ('%s-x%d-y%d-s%d-%sz%d.png' % (name, xs, ys, s, t, z))
    r = subprocess.run([sys.executable, '-I', RV, 'crop', str(png), t, str(xs), str(ys), str(s), str(z), *f[7:]],
                       capture_output=True, text=True)
    print(r.returncode, r.stdout.strip(), r.stderr.strip()[-300:])
