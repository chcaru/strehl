"""The right middle claw: the stack beside single RAW planes.   python -B claw.py night|crossed <out.png> plane plane ..."""
import json, re, struct, subprocess, sys, tempfile, pathlib, numpy as np, tifffile, rawpy, cv2      # noqa: E401
from PIL import Image
w, out, want = 'cyphogastra-' + sys.argv[1], sys.argv[2], [int(v) for v in sys.argv[3:]]
g = 'G:/strehl-work/qf-c27/masters/%s/installed/' % w
UX, UY, S = 6000, 5560, 130
x, y = 9503 - UY, UX
if w.endswith('crossed'):
    k = json.load(open('crossed/register.json')); d = complex(k['scale'], k['turn']) * complex(x - 4752, y - 3168) + complex(k['dx'], k['dy']); x, y = int(round(x + d.real)), int(round(y + d.imag))      # noqa: E702
D = tifffile.imread(g + 'result.depth.tif'); print('depth cells round the claw (plane from 0):'); print(np.rot90(D[0][(y - S) // 16:(y + S) // 16, (x - S) // 16:(x + S) // 16]).round(0).astype(int))      # noqa: E702
G = json.load(open(g + 'result.four-shot-groups.json'))['groups']; cov = json.load(open(g + 'result.depth.json'))['cover']['k']      # noqa: E702
f = lambda h: struct.unpack('>d', bytes.fromhex(h))[0]      # noqa: E731
P = [[f(q) for q in re.findall(r'\b([0-9a-f]{16})\b', l)[:4]] for l in open('G:/strehl-work/qf-c27/maps/%s.warpmap.txt' % w) if re.match(r'\d+ placed', l)]
tiles = []
for i in want:
    a, b, c = P[i][0] + 1j * P[i][1], P[i][2] + 1j * P[i][3], 4751.5 + 3167.5j
    z = 2 * (a * ((x + 1j * y - c) * cov / 2) + b) + c
    with tempfile.TemporaryDirectory(dir='G:/strehl-work/qf-c27/work') as t:
        subprocess.run(['G:/strehl-work/tb3-stack-space/strehl-raw-archive.exe', 'restore', G[i]['member1'], '--output-dir', t], check=True, capture_output=True)
        with rawpy.imread(str(next(pathlib.Path(t).iterdir()))) as r: v = r.raw_image_visible.copy()[20:20 + 6336, 32:32 + 9504]      # noqa: E701
    X, Y = int(z.real) // 2 * 2, int(z.imag) // 2 * 2
    q = v[max(Y - S, 0):Y + S, max(X - S, 0):X + S].astype(np.float32) - 512; gr = (q[::2, 1::2] + q[1::2, ::2]) / 2      # noqa: E702
    print('plane', i, 'green DN median %.0f, top %.0f, fine contrast %.2f' % (np.median(gr), np.percentile(gr, 99.5), (gr - cv2.GaussianBlur(gr, (0, 0), 2)).std()))
    tiles.append(gr)
m = np.asarray(tifffile.memmap(g + 'master.tiff', mode='r')[max(y - S, 0):y + S, x - S:x + S, 1]).astype(np.float32); m = m[:m.shape[0] // 2 * 2]; m = (m[::2, ::2] + m[1::2, ::2] + m[::2, 1::2] + m[1::2, 1::2]) / 4      # noqa: E702
hi = np.percentile(tiles[0], 99.5); tiles = [m / np.percentile(m, 99.5) * hi] + tiles      # noqa: E702
h = min(t.shape[0] for t in tiles)
im = np.hstack([np.pad(np.rot90(np.clip(t[:h] / hi, 0, 1) ** (1 / 2.2)), 2) for t in tiles])
Image.fromarray((im * 255).astype(np.uint8)).resize((im.shape[1] * 3, im.shape[0] * 3), 0).save(out); print('stack |', *want)      # noqa: E702
