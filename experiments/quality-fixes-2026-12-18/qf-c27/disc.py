import json, subprocess, sys, tempfile, pathlib, numpy as np, tifffile, rawpy, re, struct      # noqa: E401
from PIL import Image
g = 'G:/strehl-work/qf-c27/masters/cyphogastra-night/installed/'
d = tifffile.imread(g + 'result.depth.tif')[0]; v = d[d > 0]; print('cells in focus before plane 20: %.4f %%, past 163.03: %d, cells at 0: %d' % (100 * (v < 20).mean(), (v > 163.03).sum(), (d == 0).sum()))      # noqa: E702
G = json.load(open(g + 'result.four-shot-groups.json'))['groups']
f = lambda h: struct.unpack('>d', bytes.fromhex(h))[0]      # noqa: E731
P = [[f(x) for x in re.findall(r'\b([0-9a-f]{16})\b', l)[:4]] for l in open('G:/strehl-work/qf-c27/maps/cyphogastra-night.warpmap.txt') if re.match(r'\d+ placed', l)]
rows = []
for i in (30, 41, 52):
    p = G[i]['member1']; a, b = P[i][0] + 1j * P[i][1], P[i][2] + 1j * P[i][3]; c = 4751.5 + 3167.5j; z = 2 * (a * ((7743 + 5722j - c) * .9895689957663119 / 2) + b) + c      # noqa: E702
    with tempfile.TemporaryDirectory(dir='G:/strehl-work/qf-c27/work') as t:
        subprocess.run([sys.argv[1], 'restore', p, '--output-dir', t], check=True, capture_output=True)
        with rawpy.imread(str(next(pathlib.Path(t).iterdir()))) as r: v = r.raw_image_visible.copy()[20:20 + 6336, 32:32 + 9504]      # noqa: E701
    x, y = int(z.real) // 2 * 2, int(z.imag) // 2 * 2; q = v[y - 50:y + 50, x - 50:x + 50].astype(np.float32) - 512; gr = (q[::2, 1::2] + q[1::2, ::2]) / 2      # noqa: E702
    print('plane', i + 1, p[-22:], 'sensor place', x, y, 'green DN: disc', np.median(gr[22:28, 22:28]).round(1), 'round it', np.median(gr[10:40, 5:12]).round(1))
    rows.append(np.rot90(np.clip(gr / 260, 0, 1) ** (1 / 2.2)))
Image.fromarray((np.hstack(rows) * 255).astype(np.uint8)).resize((1200, 400), 0).save('night/disc-raw.png')
