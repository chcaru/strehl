"""Three panels at full size: the finished picture as sent | the same with the highlight roll-off off | the published weevil
enlarged. After ownerpairs.py: same display transform, same registration with its local correction (found once, on the
picture as sent). python kneepanels.py <sent HDR> <off HDR> <published HDR> <size> <enlarge> <out png>:<cx>,<cy> ..."""
import json, sys
sys.dont_write_bytecode = True
sys.path.insert(0, 'C:/strehl-scratch/impl/wt/qf-closeupfinish/experiments/quality-fixes-2026-12-18/qf-closeupp0/scripts')
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
import pairs as P
Q = 'C:/strehl-scratch/impl/wt/qf-closeupfinish/experiments/quality-fixes-2026-12-18/'
M = np.array(json.load(open(Q + 'qf-closeupp0/tables/reg-survey-published.json'))['M_close_to_wide']); m = 1 / abs(np.linalg.det(M[:, :2])) ** .5
A, O, B = (P.load(p) for p in sys.argv[1:4]); n = int(sys.argv[4]); z = int(sys.argv[5]); f = ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf', 18)
for spec in sys.argv[6:]:
    out, c = spec.rsplit(':', 1); cx, cy = (float(v) for v in c.split(','))
    C, how = P.local(A, B, M, cx, cy, m); a, o = P.cut(A, cx, cy, n); k = O[o[1]:o[1] + n, o[0]:o[0] + n]
    b = np.maximum(cv2.warpAffine(B, C @ np.array([[1, 0, o[0]], [0, 1, o[1]], [0, 0, 1.0]]), (n, n), flags=cv2.INTER_LANCZOS4 | cv2.WARP_INVERSE_MAP), 0)
    w = n * z; s = Image.new('RGB', (3 * w + 16, w + 30)); d = ImageDraw.Draw(s); x = '' if z == 1 else ', pixels shown %d times larger' % z
    for i, (v, t) in enumerate(((a, 'Finished picture as sent' + x), (k, 'Colour roll-off off' + x), (b, 'Published, enlarged %.2f times' % (m * z)))):
        s.paste(P.show(v).resize((w, w), 0), (i * (w + 8), 30)); d.text((i * (w + 8) + 6, 3), t, fill=(255, 255, 255), font=f)
    s.save(out); print(out, s.size, 'origin', o, how)
