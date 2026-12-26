"""Two copies of the scarab's cure for Develop: `cure3`, with what the limit of 3 changed in the window laid over it, and `shot`, with the brightest single
shot laid over 80 px round each glint. Then the picture.   python -B mine.py glint-limit-picture faults-1 lay|show"""
import shutil
import tifffile
from common import *
from folds import folder
f, what = folder('faults-1'), sys.argv[2]
PLACES = {(3171, 1985): 109, (3210, 2121): 111, (3512, 2251): 110, (4259, 2941): 122}
S = G / 'sheets'
if what == 'lay':
    w = opened('faults-1').wide
    x0, y0, W, H = corner(w)
    cure, three = (np.load(f / ('glint-%s-light.npy' % a), mmap_mode='r') for a in ('cure', 'cure-3'))
    M = np.load('G:/strehl-work/qf-review-joinblack/r4/matrix-scarab.npy')
    for arm in ('cure3', 'shot'):
        t = G / 'whole' / ('scarab-' + arm)
        t.mkdir(exist_ok=True)
        shutil.copy2(G / 'whole/scarab-cure/master.tiff', t / 'master.tiff')
        v = np.rot90(tifffile.memmap(t / 'master.tiff', mode='r+'))
        if arm == 'cure3':
            for i in range(0, len(cure), 256):
                s = np.s_[y0 + 256 + i:y0 + 256 + i + len(cure[i:i + 256]), x0 + 256:x0 + 256 + cure.shape[1]]
                v[s] += np.asarray(three[i:i + 256]) - np.asarray(cure[i:i + 256])
        else:
            for (x, y), k in PLACES.items():
                p = np.asarray(w.planes[w.numbers.index(k)])[y - y0 - 40:y - y0 + 40, x - x0 - 40:x - x0 + 40]
                v[y - 40:y + 40, x - 40:x + 40] = p.astype('f8') @ M
        v.base.flush() if hasattr(v.base, 'flush') else None
    sys.exit()
from PIL import Image, ImageDraw, ImageFont
F = lambda n, b=False: ImageFont.truetype('C:/Windows/Fonts/' + ('segoeuib.ttf' if b else 'segoeui.ttf'), n)
KEEPS = {(3171, 1985): ('100 %', '36 %', '100 %'), (3210, 2121): ('98 %', '47 %', '101 %'), (3512, 2251): ('100 %', '42 %', '99 %'), (4259, 2941): ('69 %', '35 %', '101 %')}
cols = [('unset', 'chosen recipe'), ('cure', 'the cure'), ('cure3', 'the cure, limit 3'), ('shot', 'one single shot')]
pic = [np.rot90(tifffile.memmap(S / ('scarab-%s.tiff' % a), mode='r')) for a, _ in cols]
Z, N, GAP = 8, 36, 8
cw = Z * N
W_ = 4 * cw + 3 * GAP
out = Image.new('RGB', (W_, 138 + 4 * (cw + 40)), (18, 18, 18))
d = ImageDraw.Draw(out)
d.text((8, 4), 'Green scarab: the torn glints', font=F(34, True), fill='white')
d.text((8, 50), 'Author-checked, in review. 36 x 36 px, each px shown 8 x 8. Light kept, against the brightest shot.', font=F(23), fill=(255, 170, 140))
for c, (_, t) in enumerate(cols):
    d.text((c * (cw + GAP) + 6, 94), t, font=F(27, True), fill=(255, 220, 140))
for r, ((x, y), keeps) in enumerate(KEEPS.items()):
    top = 138 + r * (cw + 40)
    for c, a in enumerate(pic):
        q = (np.asarray(a[y - N // 2:y + N // 2, x - N // 2:x + N // 2]) / 257 + .5).astype('u1').repeat(Z, 0).repeat(Z, 1)
        out.paste(Image.fromarray(q), (c * (cw + GAP), top))
        d.text((c * (cw + GAP) + 6, top + cw + 3), '%s%s' % ('%d, %d: ' % (x, y) if c == 0 else '', keeps[c] if c < 3 else 'shot %d' % PLACES[x, y]), font=F(24), fill=(225, 225, 225))
out.save(S / 'scarab-glints.png')
print(out.size)
