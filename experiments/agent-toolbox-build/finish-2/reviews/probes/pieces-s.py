import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
# pieces.py: inside the animal, how many pieces of 60 px or more part from the chosen picture by over 8 and over 16 codes, and how many of them any question looks at.
import numpy as np, cv2, tifffile, json, pathlib; from PIL import Image; Image.MAX_IMAGE_PIXELS = None
G = 'G:/strehl-work/'; F = pathlib.Path('C:/strehl-scratch/impl/wt/tb-review-finish2/finishes')
rd = lambda p: tifffile.TiffFile(p).asarray(out='memmap')
for name, a, b, off in (
                        ('green-scarab-a2', G+'finals-2026-12-26/green-scarab-a2.tif', G+'finals-2026-12-26-second-read/green-scarab-a2.tif', (-44, 181)),):
    a, b = rd(a), rd(b); H, W = a.shape[:2]; d = np.zeros((H, W), np.uint8)
    for y in range(0, H, 256): d[y:y+256] = np.minimum(np.abs(a[y:y+256].astype(np.int32) - b[y:y+256]).max(-1) // 257, 255)
    top = np.pad(np.asarray(Image.open(F/name/'chosen/outline.png')), 500); y0, x0 = off[1] + 500, off[0] + 500; on = top[y0:y0+H, x0:x0+W] > 128; del top
    on = cv2.erode(on.astype(np.uint8), np.ones((9, 9), np.uint8)); look = np.zeros((H, W), np.uint8)
    t = json.load(open(F/name/'chosen/things.json', encoding='utf-8'))['things']; z = np.load(F/name/'chosen/round-the-fills.npz')
    for q in t.get('fills', []) + t.get('crumbs', []) + t.get('cuts', []):
        h, w = z[q['name']].shape[:2]; x, y = q['corner'][0] - off[0], q['corner'][1] - off[1]; look[max(y,0):y+h, max(x,0):x+w] = 1
        if q.get('source') and q['name'] + ' source' in z.files:
            hs, ws = z[q['name'] + ' source'].shape[:2]; X, Y = x + 26 + q['source'][0], y + 26 + q['source'][1]; look[max(Y,0):Y+hs, max(X,0):X+ws] = 1
    print(name, 'animal px in the frame', int(on.sum()), f'looked at round the fills, their sources and the cuts {100*(look & on).sum()/on.sum():.2f} %')
    for T in (8, 16):
        n, lab, st, mid = cv2.connectedComponentsWithStats(((d > T) & (on > 0)).astype(np.uint8), connectivity=8); big = np.flatnonzero(st[1:, 4] >= 60) + 1
        seen = np.zeros(n, bool); seen[np.unique(lab[look > 0])] = True; print(f'  over {T} codes: {len(big)} pieces of 60 px or more, {int(st[big, 4].sum())} px; {int((~seen[big]).sum())} where no question looks', flush=True); del lab
