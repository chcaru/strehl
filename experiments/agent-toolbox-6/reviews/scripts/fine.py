import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
# fine detail (absolute Laplacian, whole picture without the words) of every frame; largest one-frame jumps; loop; black frames
import subprocess, numpy as np
B = 'G:/strehl-work/tb-wild2/bundle/'
def lap(g): return float(np.abs(g[1:-1, 1:-1] * 4 - g[:-2, 1:-1] - g[2:, 1:-1] - g[1:-1, :-2] - g[1:-1, 2:]).mean())
for n, fps in (('01-the-coast', 30), ('01-the-coast-second', 30), ('09-it-never-lived', 30), ('09-it-never-lived-second', 30), ('07-its-light-on-the-table', 30), ('07-its-light-on-the-table-second', 30), ('03-the-hall-inside', 24), ('10-a-road-of-its-own', 60)):
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', B + n + '.mp4', '-f', 'rawvideo', '-pix_fmt', 'gray', '-'], stdout=subprocess.PIPE)
    L, M, D, X, prev, first = [], [], [], [], None, None
    while True:
        b = p.stdout.read(1080 * 1350)
        if len(b) < 1080 * 1350: break
        a = np.frombuffer(b, np.uint8).reshape(1350, 1080)[:1140]; g = a.astype(np.float32)
        L.append(lap(g)); M.append(float(g.mean())); X.append(int(a.max()))
        D.append(0. if prev is None else float(np.abs(g - prev).mean())); first = g if first is None else first; prev = g
    p.wait(); L, M, D = map(np.array, (L, M, D)); r = np.abs(np.diff(L)) / np.maximum(L[:-1], .3)
    top = np.argsort(r)[::-1][:8]
    print('==', n, 'frames', len(L), 'fine', round(L.min(), 2), round(L.max(), 2)); print('  jumps', [(int(i + 1), round((i + 1) / fps, 2), f'{100 * r[i]:.1f}%', round(float(L[i]), 2), round(float(L[i + 1]), 2), 'step %.2f' % D[i + 1]) for i in top])
    print('  loop: step %.2f' % np.abs(prev - first).mean(), 'fine %.2f -> %.2f (%.1f%%)' % (L[-1], L[0], 100 * abs(L[0] - L[-1]) / L[-1]), 'all black frames', [i for i, x in enumerate(X) if x < 6])
    if n[:2] == '03':
        print('  mean light', [(i, round(M[i], 2), X[i]) for i in [*range(84, 134, 2), *range(386, 436, 2)]]); print('  around', [(i, round(M[i], 3), X[i]) for i in [*range(109, 119), *range(401, 411)]])
