"""How many places the rule would reach: greedy discs 96 px apart in the three windows laid together, and what share of the animal the windows hold."""
from common import *
import tifffile, rule
m = np.rot90(tifffile.memmap('G:/strehl-work/qf-pitcard/whole/scarab-cure3/master.tiff', mode='r')); g = np.array(m[8::16, 8::16, 1], 'f4'); ny, nx = 9504 // 16, 6336 // 16
floor, seen = np.zeros((ny, nx), bool), np.zeros((ny, nx), bool)
for n in ('left', 'top', 'six'):
    e = rule.evidence(n); a, b = e['k'].shape; j, i = e['corner'] // 16; seen[i:i + a, j:j + b] = True; floor[i:i + a, j:j + b] |= e['floor']
s = blur(np.minimum(g, .05), 3); body = s > .002; body = cv2.morphologyEx(body.astype('u1'), cv2.MORPH_OPEN, np.ones((9, 9), 'u1')) > 0
out = []
for i, j in np.argwhere(floor):
    y, x = np.ogrid[max(i-3,0):i+4, max(j-3,0):j+4]; d = floor[max(i-3,0):i+4, max(j-3,0):j+4] & (np.hypot(y - i, x - j) <= 2.5)
    if d.sum() >= 8 and all(np.hypot(i - a, j - b) >= 6 for a, b in out): out.append((i, j))
print('places in the windows', len(out), '; cells of the animal', int(body.sum()), 'in the windows', int((body & seen).sum()), '; for the whole animal by its share', round(len(out) * body.sum() / (body & seen).sum()), '; floor cells of the animal in the windows', int((floor & body).sum()))
from PIL import Image; Image.fromarray((np.stack([body * 90 + floor * 160, seen * 60 + body * 40, body * 90], -1)).clip(0, 255).astype('u1')).save(D / 'v-reach.png')
