"""Review of qf-closeupp0: the same place from the published weevil, the survey's close-up and night 11's, one transform.

    python -I three.py <mode web|half|native> <out dir> <places file> label=file.avif[@reg json from the survey frame] ...

The frame is the survey picture's. Every file is a finished full-size HDR export (PQ, Rec.2020), decoded to light. native:
400 px as in the first close-up; the others resampled (Lanczos) onto it. web: the cut 3.733 times larger, brought to the
owner's Web size by the owner's Web route (Mitchell, then the preset's sharpening; the lane checked that route against a
published pair). half: half the full size, not sharpened. The fitted similarity is corrected round each place. Shown as sRGB with 203 nits as white. Night 11
covers a slice of the depth: where it is out of focus its panel is soft and says nothing."""
import json, pathlib, sys
import cv2, numpy as np
sys.dont_write_bytecode = True
from PIL import Image, ImageDraw
sys.path.insert(0, 'C:/strehl-scratch/impl/wt/qf-closeupp0/experiments/quality-fixes-2026-12-18/qf-closeupp0/scripts')
import pairs as P
mode, out, places, *files = sys.argv[1:]
out = pathlib.Path(out); out.mkdir(parents=True, exist_ok=True)
n = 400; N = int(round(n * 9504 / 2546)) if mode == 'web' else 2 * n if mode == 'half' else n
F = []
for f in files:
    lab, p = f.split('=', 1); p, _, reg = p.partition('@')
    F.append((lab, p, P.load(p), np.array(json.load(open(reg))['M_close_to_wide']) if reg else None))
base = next(a for _, _, a, M in F if M is None)
rec = []
for line in open(places):
    if line.startswith('#') or not line.strip():
        continue
    name, cx, cy, *why = line.split(); cx, cy = int(cx), int(cy)
    x, y = min(max(cx - N // 2, 0), 9504 - N), min(max(cy - N // 2, 0), 6336 - N)
    im = Image.new('RGB', (len(F) * (n + 6) - 6, n + 18)); d = ImageDraw.Draw(im)
    for k, (lab, p, a, M) in enumerate(F):
        how = {}
        if M is None:
            t = a[y:y + N, x:x + N]
        else:
            m = 1 / abs(np.linalg.det(M[:, :2])) ** .5
            C, how = P.local(base, a, M, x + N / 2, y + N / 2, m)
            if how['correlation'] < .35: C = M
            K = C @ np.array([[1, 0, x], [0, 1, y], [0, 0, 1.0]])
            t = np.maximum(cv2.warpAffine(a, K, (N, N), flags=cv2.INTER_LANCZOS4 | cv2.WARP_INVERSE_MAP), 0)
        if mode == 'web':
            t = P.sharpen(P.resize(t, n, n))
        if mode == 'half':
            t = P.resize(t, n, n)
        im.paste(P.show(t), (k * (n + 6), 18)); d.text((k * (n + 6) + 3, 3), lab, fill=(255, 255, 255))
        rec.append(dict(place=name, origin=[x, y], cut=N, shown=n, label=lab, file=p, **how))
    im.save(out / ('%s-%s.png' % (mode, name)))
json.dump(rec, open(out / (mode + '.json'), 'w', newline='\n'), indent=1)
