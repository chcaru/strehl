"""Crops of the spots harms.py names: the layer-off picture, today's layer, ring and radius 8, one row a spot; a plain sRGB of my own, 4 x."""
import sys; from w import *; import cv2
name = sys.argv[1]; m = sys.argv[2]; P = [tuple(map(int, s.split(','))) for s in sys.argv[3:]]; X, Y = corner(WIN[name]); o = G/'cols'/name
A = [np.load(o/f'h-{m}-{t}.npy') for t in ('off', 'now', 'ring8')]; rows = []
for x, y in P:
    c = np.s_[y-Y-32:y-Y+32, x-X-32:x-X+32]; g = .35/np.percentile(A[0][c], 75); line = []
    for q in (1, 1/6):
        for a in A: v = np.clip(a[c]*g*q, 0, 1); v = np.where(v <= .0031308, 12.92*v, 1.055*np.maximum(v, 1e-9)**(1/2.4)-.055); line.append(np.pad((255*v).astype(np.uint8).repeat(4, 0).repeat(4, 1), ((0, 4), (0, 4), (0, 0))))
    line = np.hstack(line); cv2.putText(line, f'{x},{y}', (4, 16), 0, .5, (255, 255, 255), 1); rows.append(line)
cv2.imwrite(str(G/f'harm-{name}-{m}.png'), np.vstack(rows)[..., ::-1])
