"""Is the grain that only the third arm shows in the sharpest single RAWs?  green of the arms (binned 2 x 2) | mean green of the four shots of the sharpest planes, one plane at a time."""
import json, subprocess, sys, tempfile, pathlib, numpy as np, tifffile, rawpy, re, struct, cv2      # noqa: E401
from PIL import Image
g = 'G:/strehl-work/qf-c27/masters/cyphogastra-night/'; ARMS = ('installed', 'ring-hits', 'ring-floor-hits')      # noqa: E702
G = json.load(open(g + 'installed/result.four-shot-groups.json'))['groups']; f = lambda h: struct.unpack('>d', bytes.fromhex(h))[0]      # noqa: E702, E731
P = [[f(x) for x in re.findall(r'\b([0-9a-f]{16})\b', l)[:4]] for l in open('G:/strehl-work/qf-c27/maps/cyphogastra-night.warpmap.txt') if re.match(r'\d+ placed', l)]
D = [tifffile.imread(g + a + '/result.depth.tif')[0] for a in ('installed', 'ring-floor-hits')]; M = [tifffile.memmap(g + a + '/master.tiff', mode='r') for a in ARMS]      # noqa: E702
def raw(p):
    with tempfile.TemporaryDirectory(dir='G:/strehl-work/qf-c27/work') as t:
        subprocess.run([sys.argv[1], 'restore', p, '--output-dir', t], check=True, capture_output=True)
        with rawpy.imread(str(next(pathlib.Path(t).iterdir()))) as r: return r.raw_image_visible.copy()[20:20 + 6336, 32:32 + 9504]      # noqa: E701
hp = lambda t: (lambda u: u - cv2.GaussianBlur(u, (0, 0), 4))(np.log(np.maximum(t, 1e-5)))      # noqa: E731
rows, S = [], 48
for name, ux, uy in (('j', 3118 + 40, 6525 + 50), ('d', 2528, 2255), ('g', 2912, 2511), ('h', 3060, 1903), ('e', 4180, 3290)):
    x, y = 9503 - uy, ux; k0 = [float(np.median(d[y // 16 - 2:y // 16 + 3, x // 16 - 2:x // 16 + 3])) for d in D]      # noqa: E702
    arms = [np.asarray(m[y - S:y + S, x - S:x + S, 1]).reshape(S, 2, S, 2).mean((1, 3)) for m in M]
    best = []
    for i in range(int(k0[1]) - 6, int(k0[1]) + 7, 2):
        a, b = P[i][0] + 1j * P[i][1], P[i][2] + 1j * P[i][3]; c = 4751.5 + 3167.5j; z = 2 * (a * ((x + 1j * y - c) * .9895689957663119 / 2) + b) + c      # noqa: E702
        first = int(re.search(r'frame-(\d+)', G[i]['member1']).group(1)); acc = 0      # noqa: E702
        for m in (0, 1):      # two shots a plane: green at every place
            ox, oy = (0, 0) if m == 0 else tuple(G[i]['members'][0]['offset']); q = raw(re.sub(r'frame-\d+', 'frame-%06d' % (first + m), G[i]['member1'])).astype(np.float32) - 512      # noqa: E702
            xx, yy = int(round(z.real)) // 2 * 2 + ox, int(round(z.imag)) // 2 * 2 + oy; w = q[yy - S:yy + S, xx - S:xx + S]      # noqa: E702
            gg = np.zeros((S, S), np.float32)
            for sy in (0, 1):
                for sx in (0, 1):
                    if ((xx + sx) + (yy + sy)) % 2 == 1: gg += w[sy::2, sx::2] / 2      # noqa: E701
            acc = acc + gg / 2
        best.append((float(hp(cv2.GaussianBlur(acc, (0, 0), .7)).std()), i + 1, acc))
    s, p, w = max(best, key=lambda t: t[0]); t = hp(w)      # noqa: E702
    def r(u):
        u = hp(u).astype(np.float32); res = cv2.matchTemplate(u, t[6:-6, 6:-6].astype(np.float32), cv2.TM_CCOEFF_NORMED); return round(float(res.max()), 2)      # noqa: E702
    print(name, 'depth cells: installed %.0f, rule %.0f; sharpest plane looked at %d; match of fine pattern with it: ' % (*k0, p), {a: r(u) for a, u in zip(ARMS, arms)})
    v = [np.clip(u / np.percentile(arms[2], 98), 0, 1) for u in arms] + [np.clip(w / np.percentile(w, 98), 0, 1)]
    rows.append(np.hstack([np.pad(np.rot90(u) ** (1 / 2.2), 2) for u in v]))
im = Image.fromarray((np.vstack(rows) * 255).astype(np.uint8)); im.resize((im.width * 5, im.height * 5), 0).save('night/grain.png')      # noqa: E702
