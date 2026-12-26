"""A. A copy of the dragonfly's kept window with some planes only, for the ENGINE's own fold.  python -B subset.py <name> <first> <last>"""
from lib import *
import hashlib, shutil
name, a, b = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); n = 'dragonfly'; to = ME / 'kept' / name; to.mkdir(parents=True, exist_ok=True)
h = json.loads((KEPT / n / 'window.json').read_bytes()); w_, h_ = h['rect'][2:]; N = w_ * h_
long = lambda l: 4 * N if l > N else 2 * N + 8 * l
h['frames'] = [f for f in h['frames'] if a <= f['plane'] <= b]; at = 0
with open(KEPT / n / 'planes.bin', 'rb') as g, open(to / 'planes.bin', 'wb') as o:
    for f in h['frames']:
        for q in f['blocks']: g.seek(q[0]); d = g.read(long(q[1])); assert hashlib.sha256(d).hexdigest() == q[2]; o.write(d); q[0] = at; at += len(d)
text = json.dumps(h).encode(); (to / 'window.json').write_bytes(text); (to / 'window.sha256').write_text(hashlib.sha256(text).hexdigest()); shutil.copyfile(KEPT / n / 'whole.f32', to / 'whole.f32'); print(name, len(h['frames']), 'planes', at / 1e9, 'GB')
