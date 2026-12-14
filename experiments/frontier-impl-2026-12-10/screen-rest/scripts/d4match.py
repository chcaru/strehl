"""D4 (Relief) at the specification's stage with the exposure matched (lane screen-rest, follow-up of 2026-12-14).

Built on the review's d4spec.py (reviews/screen-rest/scripts/d4spec.py, impl/review-screen d25d877cf): the research
round's llf.py (sigma 1 stop, alpha 1, beta 0.6) on the master's luminance (the placement's norm), the pivot the
median log2 luminance of the whole picture's subject (matte: today's developed picture above 1e-3 display-linear),
over the crop plus 600 px; the gain multiplies the master's three channels there; the modified master (scratch) is
developed by candidate 10's CLI with the owner's own recipe.

The change here: one global exposure factor k multiplies the relief gain so that the subject's mean display-linear
luminance inside the crop equals today's (found by a secant on log k, at most four develops, to 1 %). So the
pair differs in relief, not in overall brightness. Ground pixels (outside the matte) keep the master's value.

  python d4match.py <tag> <x> <y> <s> [beta]
"""
import json
import pathlib
import subprocess
import sys

import numpy as np
import tifffile

import sr

sys.path.insert(0, 'C:/strehl-scratch/impl/wt/screen-rest/experiments/frontier-2026-12-10/rendering')
import llf  # noqa: E402

SCR = sr.SCR
tag = sys.argv[1]
x, y, s = map(int, sys.argv[2:5])
beta = float(sys.argv[5]) if len(sys.argv) > 5 else 0.6
src = sr.LIB / sr.PICS[tag] / 'master.tiff'
with tifffile.TiffFile(str(src)) as t:
    desc = t.pages[0].description
    m = t.pages[0].asarray()
base = json.loads(desc.split('DisplayBaseline: ', 1)[1].split('\n')[0])
W8 = np.array([0.2126, 0.7152, 0.0722], np.float32)


def norm(v):
    return np.maximum(v @ W8, 0.0722 * v.max(-1))


def disp_lum(u16):
    return sr.luma(u16)


today_full = tifffile.memmap(str(SCR / 'dev' / tag / 'full.tiff'))
sub = m[::8, ::8]
ns = norm(sub)
ms = (disp_lum(np.asarray(today_full[::8, ::8])) > 1e-3) & (ns > 0)
pivot = float(np.median(np.log2(np.maximum(ns[ms], 1e-9))))
pad = 600
H, W, _ = m.shape
x0, y0, x1, y1 = max(0, x - pad), max(0, y - pad), min(W, x + s + pad), min(H, y + s + pad)
win = m[y0:y1, x0:x1].astype(np.float64)
n = norm(win)
mask = (disp_lum(np.asarray(today_full[y0:y1, x0:x1])) > 1e-3) & (n > 0)
l = np.log2(np.maximum(n, 1e-9)).astype(np.float32)
out = llf.llf(l, sigma=1.0, alpha=1.0, beta=beta, pivot=pivot, mask=mask)
gain0 = np.where(mask, 2.0 ** (out - l), 1.0)
today = np.array(today_full[y:y + s, x:x + s])
cm = mask[y - y0:y - y0 + s, x - x0:x - x0 + s]
target = float(disp_lum(today)[cm].mean())
work = SCR / 'd4' / tag
work.mkdir(parents=True, exist_ok=True)
CLI = SCR / 'bin' / 'strehl-cli.exe'


def develop(k):
    gain = np.where(mask, gain0 * k, 1.0)
    m2 = m.copy()
    m2[y0:y1, x0:x1] = (win * gain[..., None]).astype(np.float32)
    mp = work / 'master-tmp.tiff'
    tifffile.imwrite(str(mp), m2, photometric='rgb', description=desc, metadata=None, rowsperstrip=1)
    del m2
    outp = work / 'full-tmp.tiff'
    r = subprocess.run([str(CLI), 'develop', '--recipe', str(SCR / 'dev' / tag / 'recipe.json'), '--out', str(outp),
                        str(mp)], capture_output=True, text=True)
    mp.unlink()
    if r.returncode:
        sys.exit('develop exit %d %s' % (r.returncode, r.stderr[-500:]))
    mm = tifffile.memmap(str(outp))
    c = np.array(mm[y:y + s, x:x + s])
    del mm
    outp.unlink()
    return c, float(disp_lum(c)[cm].mean())


log = []
ks = [1.0]
crop, mean = develop(1.0)
log.append((1.0, mean / target))
unmatched = crop
k_prev, r_prev = 0.0, np.log(mean / target)
k = np.log(target / mean)          # first guess: display mean scales about linearly with exposure
for _ in range(4):
    crop, mean = develop(float(np.exp(k)))
    r = np.log(mean / target)
    log.append((float(np.exp(k)), mean / target))
    if abs(r) < 0.01:
        break
    k, k_prev, r_prev = k - r * (k - k_prev) / (r - r_prev), k, r
lt, lu, lm = disp_lum(today), disp_lum(unmatched), disp_lum(crop)
def stops(a):
    return [float(np.percentile(np.log2(np.maximum(a[cm], 1e-6) / np.maximum(lt[cm], 1e-6)), q)) for q in (5, 50, 95)]
res = {'tag': tag, 'x': x, 'y': y, 's': s, 'beta': beta, 'pivot_log2': pivot, 'iterations': log,
       'unmatched_change_stops_p5_p50_p95': stops(lu), 'matched_change_stops_p5_p50_p95': stops(lm),
       'matched_k': log[-1][0], 'ground_px': int((~cm).sum()),
       'ground_changed_px': int((crop[~cm] != today[~cm]).any(-1).sum())}
print(json.dumps(res))
(SCR / 'results' / f'd4match-{tag}-x{x}-y{y}.json').write_text(json.dumps(res, indent=1))
print(sr.panel(f'd4-{tag}-full-x{x}-y{y}-s{s}-today-vs-specstage-relief{beta}-unmatched-vs-matched',
               [today, unmatched, crop], ['today', f'relief {beta}, spec stage', f'relief {beta}, exposure matched']))
