from shots import *
from PIL import Image, ImageDraw, ImageFont
c, n, m0 = mm(CH), mm(NEW), up(M0); S = Shots('scarab', M0); r, k = 56, 3; P = [(4346, 4986), (4132, 4354)]; w = 2*r*k; g = 9
f = lambda s, b='': ImageFont.truetype(f'C:/Windows/Fonts/segoeui{b}.ttf', s); q = S.sharp([(x-44, y+181) for x, y in P]); print([S.w.numbers[p[0]] for p in q])
im = Image.new('RGB', (4*w + 5*g, 96 + 2*(w+g) + 74), (24, 24, 24)); d = ImageDraw.Draw(im); d.text((g, 8), 'Green scarab: a fine grid beside the yellow bumps, three times as large', font=f(25, 'b'), fill='white')
for i, t in enumerate(('the merge, not finished', 'your chosen picture', 'the newer one, glints mended', 'one sharp single shot')): d.text((g + i*(w+g), 58), t, font=f(21), fill=(220, 220, 220))
feat = lambda v: np.concatenate([np.sqrt(np.maximum(v, 0)), np.maximum(v, 0)**.25, np.maximum(v, 0), np.ones_like(v[..., :1])], -1); b = lambda a: cv2.GaussianBlur(a, (0, 0), 3)
for j, ((x, y), p) in enumerate(zip(P, q)):
    s = lambda a, dx=0, dy=0: np.asarray(a[y+dy-r:y+dy+r, x+dx-r:x+dx+r], np.float32); C = s(c) / 65535; out = []
    for v in (s(m0, -44, 181), S.cut(p[0], x-44, y+181, r)): t = np.linalg.lstsq(feat(b(v)).reshape(-1, 10), b(C).reshape(-1, 3), rcond=None)[0]; out.append((np.clip(feat(v) @ t, 0, 1) * 255).astype(np.uint8))
    for i, v in enumerate((out[0], eight(s(c)), eight(s(n)), out[1])): im.paste(Image.fromarray(big(v, k)), (g + i*(w+g), 96 + j*(w+g)))
y = 96 + 2*(w+g); d.text((g, y), 'Lines two pixels apart: in the merge already, a trace stronger in the chosen picture, gone here in the newer one, and not in the shot.', font=f(20), fill=(200,)*3)
d.text((g, y + 30), 'The merge and the shot are shown in the tone of the chosen picture. Nothing else was done to any of them.', font=f(20), fill=(200,)*3)
im.save(O + 'for-the-root/scarab-grids.png'); print(im.size)
import json; R = json.load(open('g4.json'))
for a in ('chosen', 'newer'): v = [x[3] for x in R[a] if np.isfinite(x[3])]; print(a, 'depth 50/90/most', np.percentile(v, [50, 90, 100]))
