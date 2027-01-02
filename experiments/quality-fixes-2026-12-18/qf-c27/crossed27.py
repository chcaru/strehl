"""The Cyphogastra under crossed light beside the harsh one.   python -B crossed27.py register | sheet | at <out> <arms,comma> name:x,y,side,enlargement,gainA,gainX ..."""
import json, sys, numpy as np, tifffile, cv2      # noqa: E401
from PIL import Image, ImageDraw
G = 'G:/strehl-work/qf-c27/masters/'; H, W = 6336, 9504      # noqa: E702
A = {n: G + p for n, p in (('harsh installed', 'cyphogastra-night/installed'), ('harsh ring-floor-hits', 'cyphogastra-night/ring-floor-hits'), ('crossed installed', 'cyphogastra-crossed/installed'), ('crossed ring-floor-hits', 'cyphogastra-crossed/ring-floor-hits'))}
M = {}


def m(n):
    return M.setdefault(n, tifffile.memmap(A[n] + '/master.tiff', mode='r'))


def edge(t):      # structure without its brightness: the two lights differ
    g = np.log(np.maximum(np.asarray(t, np.float32)[:, :, :2].mean(2), 3e-4))
    g = cv2.GaussianBlur(g, (0, 0), 1.5)
    e = np.hypot(cv2.Sobel(g, cv2.CV_32F, 1, 0), cv2.Sobel(g, cv2.CV_32F, 0, 1))
    return e - cv2.GaussianBlur(e, (0, 0), 24)


def find(x, y, n=420, r=60):      # master x, y of the harsh picture -> the crossed picture's, and how well they match
    x0, y0 = min(max(x - n // 2, r), W - n - r), min(max(y - n // 2, r), H - n - r)
    t, s = edge(m('harsh installed')[y0:y0 + n, x0:x0 + n]), edge(m('crossed installed')[y0 - r:y0 + n + r, x0 - r:x0 + n + r])
    c = cv2.matchTemplate(s, t, cv2.TM_CCOEFF_NORMED)
    _, v, _, (i, j) = cv2.minMaxLoc(c)
    sub = lambda a, b, d: 0 if a - 2 * b + d == 0 else .5 * (a - d) / (a - 2 * b + d)      # noqa: E731
    fx = sub(*c[j, i - 1:i + 2]) if 0 < i < 2 * r else 0
    fy = sub(*c[j - 1:j + 2, i]) if 0 < j < 2 * r else 0
    return i - r + fx, j - r + fy, v


if sys.argv[1] == 'register':
    at = []
    for y in range(700, 5900, 400):
        for x in range(1100, 8700, 400):
            if float(np.median(m('harsh installed')[y - 100:y + 100:8, x - 100:x + 100:8, 1])) > .001:
                dx, dy, v = find(x, y)
                if v > .45:
                    at.append((x, y, dx, dy, v))
    q = np.array(at)
    z, w = (q[:, 0] - W / 2) + 1j * (q[:, 1] - H / 2), q[:, 2] + 1j * q[:, 3]
    keep = np.ones(len(z), bool)
    for _ in range(6):
        k = np.linalg.lstsq(np.column_stack([z[keep], np.ones(keep.sum())]), w[keep], rcond=None)[0]
        e = abs(w - k[0] * z - k[1])
        keep = e < max(1.5, 2.5 * np.median(e))
    print('places matched', len(q), 'used', int(keep.sum()), '| shift %.2f, %.2f px, scale %+.0f ppm, turn %+.4f degrees, rest median %.2f px' % (k[1].real, k[1].imag, k[0].real * 1e6, np.degrees(k[0].imag), np.median(e[keep])))
    json.dump(dict(scale=k[0].real, turn=k[0].imag, dx=k[1].real, dy=k[1].imag, used=int(keep.sum()), rest=float(np.median(e[keep]))), open('crossed/register.json', 'w'))


def there(x, y):
    k = json.load(open('crossed/register.json'))
    d = complex(k['scale'], k['turn']) * complex(x - W / 2, y - H / 2) + complex(k['dx'], k['dy'])
    return x + d.real, y + d.imag


def crop(n, ux, uy, side, k, gain):
    x, y = W - 1 - uy, ux
    if n.startswith('crossed'):
        x, y = there(x, y)
    x0, y0 = int(round(x)) - side // 2, int(round(y)) - side // 2
    a = np.zeros((side, side, 3), np.float32)
    x1, y1 = max(x0, 0), max(y0, 0)
    p = np.asarray(m(n)[y1:min(y0 + side, H), x1:min(x0 + side, W)])
    a[y1 - y0:y1 - y0 + p.shape[0], x1 - x0:x1 - x0 + p.shape[1]] = p
    a = np.clip(np.rot90(a) * gain, 0, 1)
    a = np.where(a <= .0031308, 12.92 * a, 1.055 * a ** (1 / 2.4) - .055)
    return Image.fromarray((a * 255 + .5).astype(np.uint8)).resize((side * k, side * k), Image.NEAREST)


def sheet(rows, arms, out):
    w = rows[0][3] * rows[0][4]
    im = Image.new('RGB', ((w + 8) * len(arms) + 8, (w + 26) * len(rows) + 8), (32, 32, 32))
    d = ImageDraw.Draw(im)
    for j, (name, ux, uy, side, k, ga, gx) in enumerate(rows):
        for i, n in enumerate(arms):
            g = gx if n.startswith('crossed') else ga
            im.paste(crop(n, ux, uy, side, k, g), (8 + i * (w + 8), 26 + j * (w + 26)))
            d.text((10 + i * (w + 8), 8 + j * (w + 26)), '%s: %s (%d, %d), gain %g' % (n, name, ux, uy, g), fill=(230, 230, 230))
    im.save(out, **({'quality': 93, 'subsampling': 0} if out.endswith('jpg') else {}))


if sys.argv[1] == 'at':
    r = []
    for s in sys.argv[4:]:
        n, v = s.split(':'); v = v.split(','); r.append((n, *[int(q) for q in v[:4]], float(v[4]), float(v[5])))      # noqa: E702
    sheet(r, sys.argv[3].split(','), sys.argv[2])
