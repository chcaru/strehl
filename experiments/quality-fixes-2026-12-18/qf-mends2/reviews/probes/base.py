"""Shared: a guard of 2.5 GB, the chosen file and the trial (read only), the window's place, the mends and discs of the author's record. x, y are px of the upright merge, the file's own frame."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import json, pathlib, numpy as np, cv2
A = pathlib.Path('G:/strehl-work/qf-mends2/trial-4'); R = pathlib.Path('G:/strehl-work/qf-review-mends2'); O = R / 'out'; REC = json.loads((A / 'record.json').read_text()); MENDS, DISCS = REC['mends'], REC['discs']; X0, Y0, WW, HH = REC['window']['place']
CHOSEN = pathlib.Path('G:/strehl-work/finals-2026-12-26/sternocera-b-deep.tiff'); TRIAL = A / 'files/black-jewel-beetle-b-deep.tiff'
yy, xx = np.mgrid[-6:7, -6:7]; rr = np.hypot(yy, xx); KERNEL = ((rr < 1.3) / (rr < 1.3).sum() - ((rr > 2.8) & (rr < 5.6)) / ((rr > 2.8) & (rr < 5.6)).sum()).astype(np.float32); ff = lambda a: cv2.filter2D(a, cv2.CV_32F, KERNEL); mx = lambda a, k=3: cv2.dilate(a, np.ones((k, k), np.uint8))
def part(n): return np.load(O / f'{n}.npy', mmap_mode='r')          # 'chosen', 'trial', 'shot': the window's place, steps of 65535 (shot: steps of 255, float)
def tile(cells, words, z=5):
    r = np.hstack([np.pad(np.clip(np.asarray(c), 0, 255).astype(np.uint8)[..., ::-1].repeat(z, 0).repeat(z, 1), ((16, 2), (1, 1), (0, 0))) for c in cells]); r = np.ascontiguousarray(r); cv2.putText(r, words, (3, 12), 0, .42, (255,) * 3, 1, cv2.LINE_AA); return r
def sheet(name, rows, cols=1):
    w = max(r.shape[1] for r in rows); rows = [np.pad(r, ((0, 0), (0, w - r.shape[1]), (0, 0))) for r in rows]; rows += [np.zeros_like(rows[0])] * (-len(rows) % cols); cv2.imwrite(str(O / f'{name}.png'), np.vstack([np.hstack(rows[i:i + cols]) for i in range(0, len(rows), cols)]))
