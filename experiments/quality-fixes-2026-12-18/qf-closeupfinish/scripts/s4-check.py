"""Step 4: are the two exports what they should be? python s4-check.py <Web avif> <HDR avif> <before avif> <spots json> <out txt>
Size and tags by exiftool; the HDR export against the same recipe developed by the command line before the dots were cleared
(must differ only by coding noise away from the dots); the Web export against the HDR export reduced by the owner's Web
route; the cleared places; the desktop's own preview against the HDR export."""
import json, subprocess, sys
sys.dont_write_bytecode = True
sys.path.insert(0, 'C:/strehl-scratch/impl/wt/qf-closeupfinish/experiments/quality-fixes-2026-12-18/qf-closeupp0/scripts')
import cv2, numpy as np
from PIL import Image
import pairs as P
web, hdr, bef, spots, out = sys.argv[1:6]; L = []
def say(s): L.append(s); print(s, flush=True)
for f in (web, hdr):
    r = subprocess.run(['exiftool', '-s', '-ImageSize', '-FileSize', '-Software', '-Artist', '-Copyright', '-ImageDescription', '-ColorPrimaries', '-TransferCharacteristics', '-ImagePixelDepth', '-GPS*', '-SerialNumber', f], capture_output=True, text=True, encoding='utf-8', errors='replace')
    say(f.replace('\\', '/').split('/')[-1] + ': ' + '; '.join(' '.join(x.split()) for x in r.stdout.splitlines()))
A, B, C = P.load(web), P.load(hdr), P.load(bef)
say('shapes %s %s' % (A.shape, B.shape))
M = np.ones(B.shape[:2], bool)
for x, y in json.load(open(spots)):
    a, b = max(y - 30, 0), max(x - 30, 0)
    say('dot (%d, %d): brightest %.2f nits before, %.4f after' % (x, y, C[a:y + 31, b:x + 31].max(), B[a:y + 31, b:x + 31].max()))
    M[a:y + 31, b:x + 31] = False
d = np.abs(B - C).max(-1); t = np.maximum(C.max(-1), 1)
say('HDR export against the recipe developed before clearing, away from the dots: relative difference median %.4f, 99.9 %% %.4f; pixels lit in one and black in the other (over 0.5 nits) %d' % (np.median((d / t)[M]), np.percentile((d / t)[M], 99.9), int((((B.max(-1) <= 0) != (C.max(-1) <= 0)) & (d > .5) & M).sum())))
R = P.sharpen(P.resize(B, 2546, 1697)); e = np.abs(A - R).max(-1) / np.maximum(R.max(-1), 1)
say('Web export against the HDR export reduced by the Web route: relative difference median %.4f, 99 %% %.4f, 99.9 %% %.4f' % tuple(np.percentile(e, (50, 99, 99.9))))
for n, v in (('Web', A), ('HDR', B)):
    say('%s: exactly black %.2f %% of the frame, brightest %.0f nits' % (n, 100 * (v.max(-1) <= 0).mean(), v.max()))
try:
    p = np.asarray(Image.open('C:/strehl-scratch/impl/qf-closeupfinish/work/preview.png').convert('RGB')).astype(float); h, w = p.shape[:2]
    q = np.asarray(P.show(np.maximum(cv2.resize(B, (w, h), interpolation=cv2.INTER_AREA), 0))).astype(float)
    say('desktop preview %dx%d against the HDR export by the pairs transform: correlation %.4f; mean levels %.1f and %.1f of 255; median difference %.1f' % (w, h, np.corrcoef(p.ravel(), q.ravel())[0, 1], p.mean(), q.mean(), np.median(np.abs(p - q))))
except Exception as x:
    say('preview not compared: %r' % x)
open(out, 'w', newline='\n').write('\n'.join(L) + '\n')
