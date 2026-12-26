import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import subprocess, numpy as np
from PIL import Image
B = r'G:\strehl-work\tb-wild2\bundle\\'
def read(n, a, b):
    out = subprocess.run(['ffmpeg', '-v', 'error', '-i', B + n + '.mp4', '-vf', f"select='between(n,{a},{b})'", '-vsync', '0', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
    return np.frombuffer(out, np.uint8).reshape(b - a + 1, -1, 1080, 3)
def lap(x):
    g = x.astype(np.float32).mean(2); return float(np.abs(g[1:-1, 1:-1] * 4 - g[:-2, 1:-1] - g[2:, 1:-1] - g[1:-1, :-2] - g[1:-1, 2:]).mean())
for n, spots, N in (('09-it-never-lived-second', (249,), 482), ('09-it-never-lived', (249, 250), 482), ('03-the-hall-inside', (110, 111, 407), 480), ('01-the-coast-second', (250,), 1050), ('07-its-light-on-the-table-second', (250,), 450)):
    for s in spots:
        f = read(n, s - 2, s + 3)
        print(n, s, 'step', [round(float(np.abs(f[i + 1].astype(int) - f[i]).mean()), 2) for i in range(5)], 'fine', [round(lap(x), 2) for x in f])
        Image.fromarray(np.hstack([f[1][500:900, 340:740], f[2][500:900, 340:740], f[3][500:900, 340:740], f[4][500:900, 340:740]])).save(rf'G:\strehl-work\tb-review-wild2\frames\pop-{n}-{s}.png')
        Image.fromarray(np.hstack(list(f[1:5])))  .resize((2160, f.shape[1] // 2)).save(rf'G:\strehl-work\tb-review-wild2\frames\popw-{n}-{s}.jpg', quality=88)
    a, z = read(n, 0, 1), read(n, N - 2, N - 1)
    print('   loop: last to first %.2f; within end %.2f; within start %.2f' % tuple(float(np.abs(p.astype(int) - q).mean()) for p, q in ((z[1], a[0]), (z[0], z[1]), (a[0], a[1]))), 'fine last %.2f first %.2f' % (lap(z[1]), lap(a[0])))
    Image.fromarray(np.hstack([z[1][300:800, 300:800], a[0][300:800, 300:800]])).save(rf'G:\strehl-work\tb-review-wild2\frames\loop-{n}.png')
