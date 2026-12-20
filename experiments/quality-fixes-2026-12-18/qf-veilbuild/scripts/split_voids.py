"""qf-veilbuild: the audit's void components split into veil removed or harm, against an in-focus witness.

    python -I split_voids.py <today> <arm> <witness master> <plan dump prefix> [min px] [cx,cy]

Voids as audit.py: arm under half of today, today over max(its 20th luma percentile, 0.005), 8-connected,
components of `min px` (default 4) or more. The witness (a plane-window render with its own alignment) is
registered to today by phase correlation of log green over 512 px about (cx, cy) (default 1250, 2050), one shift
for the whole read. Per component: size, place, the plan's act share over its cells, and the mean luma of today,
arm and witness over its pixels. Verdict: "veil removed" when the arm is nearer the witness than today is (in log
luma), "harm" when today is nearer; components out of the witness's registered area are "unread".
UNVERIFIED for components far from (cx, cy): the one shift may not hold there (the review's halves needed
different shifts per render, not per place).
With --window=a-b (the witness's plane window), a component whose cells' median near depth lies outside a-3..b+3 is
"unread" (the witness is not in focus there); with --reach=R, so is a component more than R px from (cx, cy).
"""
import sys

import numpy as np
import tifffile
from scipy import ndimage as ndi

LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)
opts = dict(a[2:].split('=', 1) for a in sys.argv[1:] if a.startswith('--'))
sys.argv = [a for a in sys.argv if not a.startswith('--')]
pt, pa, pw, pre = sys.argv[1:5]
win = tuple(int(v) for v in opts['window'].split('-')) if 'window' in opts else None
reach = float(opts['reach']) if 'reach' in opts else None
minpx = int(sys.argv[5]) if len(sys.argv) > 5 else 4
cx, cy = (int(v) for v in sys.argv[6].split(',')) if len(sys.argv) > 6 else (1250, 2050)


def luma(m, y0, y1):
    return np.asarray(m[y0:y1, :, :3], dtype=np.float32) @ LUMA


mt, ma, mw = (tifffile.memmap(p, mode='r') for p in (pt, pa, pw))
H, W = mt.shape[:2]


def shift(size=512):
    x, y = cx - size // 2, cy - size // 2
    a = np.log(np.maximum(np.asarray(mt[y:y + size, x:x + size, 1], np.float64), 1e-4))
    b = np.log(np.maximum(np.asarray(mw[y:y + size, x:x + size, 1], np.float64), 1e-4))
    a -= a.mean()
    b -= b.mean()
    win = np.outer(np.hanning(size), np.hanning(size))
    r = np.fft.fft2(b * win) * np.conj(np.fft.fft2(a * win))
    c = np.real(np.fft.ifft2(r / np.maximum(np.abs(r), 1e-12)))
    iy, ix = np.unravel_index(np.argmax(c), c.shape)
    return int(ix if ix < size // 2 else ix - size), int(iy if iy < size // 2 else iy - size), float(c.max())


dx, dy, peak = shift()
print('witness %s shift onto today (dx, dy) = (%d, %d), peak %.3f' % (pw, dx, dy, peak))
info = dict(line.split(' ', 1) for line in open(pre + '-grid.txt').read().splitlines() if ' ' in line)
gw, gh = int(info['width']), int(info['height'])
act = np.fromfile(pre + '-act.f32', dtype='<f4').reshape(gh, gw)
zn = np.fromfile(pre + '-znear.f32', dtype='<f4').reshape(gh, gw)
CS = mt.shape[1] // gw
rows = []
vfloor = None
for y0 in range(0, H, 512):
    y1 = min(y0 + 512, H)
    t = luma(mt, y0, y1)
    if vfloor is None:
        vfloor = max(float(np.percentile(luma(mt, 0, H)[::8, ::8], 20)), 0.005)
    a = luma(ma, y0, y1)
    rows.append((a < 0.5 * t) & (t > vfloor))
void = np.concatenate(rows, 0)
lab, n = ndi.label(void, structure=np.ones((3, 3)))
sizes = ndi.sum(void, lab, np.arange(1, n + 1))
objs = ndi.find_objects(lab)
keep = [i for i in range(n) if sizes[i] >= minpx]
print('voids: %d components of %d px or more, %d px' % (len(keep), minpx, int(sum(sizes[i] for i in keep))))
tally = {'veil removed': [0, 0], 'harm': [0, 0], 'unread': [0, 0]}
for i in sorted(keep, key=lambda k: -sizes[k]):
    sy, sx = objs[i]
    m = lab[sy, sx] == i + 1
    t = np.asarray(mt[sy, sx, :3], np.float32) @ LUMA
    a = np.asarray(ma[sy, sx, :3], np.float32) @ LUMA
    ys, xs = sy.start + dy, sx.start + dx
    cz = zn[sy.start // CS:(sy.stop + CS - 1) // CS, sx.start // CS:(sx.stop + CS - 1) // CS]
    zmed = float(np.nanmedian(cz)) if np.isfinite(cz).any() else float('nan')
    far = reach is not None and np.hypot(sx.start - cx, sy.start - cy) > reach
    outwin = win is not None and not (win[0] - 3 <= zmed <= win[1] + 3)
    if ys < 0 or xs < 0 or ys + m.shape[0] > H or xs + m.shape[1] > W or far or outwin:
        verdict, wv = 'unread', float('nan')
    else:
        wv = float((np.asarray(mw[ys:ys + m.shape[0], xs:xs + m.shape[1], :3], np.float32) @ LUMA)[m].mean())
        tv, av = float(t[m].mean()), float(a[m].mean())
        if wv <= 0:
            verdict = 'unread'
        else:
            verdict = 'veil removed' if abs(np.log(av / wv)) < abs(np.log(tv / wv)) else 'harm'
    cells = act[sy.start // CS:(sy.stop + CS - 1) // CS, sx.start // CS:(sx.stop + CS - 1) // CS]
    tally[verdict][0] += 1
    tally[verdict][1] += int(sizes[i])
    print('  %5d px at (%d, %d): act %.2f; near depth %.1f; today %.5f arm %.5f witness %.5f -> %s' % (
        sizes[i], sx.start, sy.start, float((cells > 0).mean()), zmed, float(t[m].mean()), float(a[m].mean()), wv,
        verdict))
print('tally: ' + '; '.join('%s %d components %d px' % (k, v[0], v[1]) for k, v in tally.items()))
