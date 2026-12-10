"""HDR export: what the present path shows in nits, what a body-referred path with a headroom-aware shoulder
would show, and how large a gain map (SDR base + log2 HDR/SDR) would be.

  python hdr.py <name> <scene pickle>

Present path (crates/strehl-edit: developed_sample, avif.rs), per pixel: placement; sRGB code per channel
extended above 1; the display contrast curve below code 1 and a straight line of slope (1 - contrast) above;
decode; x 203 nits; into BT.2020; blended toward grey into 0..1000 nits; PQ, 10 bit.
Proposed: de-veiled body placement (the SDR chain's), a log shoulder on luminance from the knee to the top
that lands the picture's brightest sample on the display's headroom H = peak / reference white (SDR: H = 1),
the contrast curve below white as now. Luminance only here (the colour path is the SDR chain's).
Statistics on every 4th row and column of the master (native samples, not averages), subject only.
"""
import json
import pathlib
import pickle
import sys
import numpy as np
from scipy import ndimage as ndi
import rl, matte, pipe

name, scp = sys.argv[1], sys.argv[2]
d = rl.SCRATCH / 'm' / name
m = rl.Master(d / 'master.tiff')
mt = matte.Matte(d / 'key-on.tiff', d / 'key-off.tiff')
S = pickle.load(open(scp, 'rb'))
REF, PEAK, C = 203.0, 1000.0, m.contrast
H = PEAK / REF


def present_nits(p):
    x = np.where(p <= 0.0031308, p * 12.92, 1.055 * np.power(np.maximum(p, 0), 1 / 2.4) - 0.055)
    st = np.where(x <= 1.0, x + (x * x * (3 - 2 * x) - x) * C, 1.0 + (x - 1.0) * max(1 - C, 0.01))
    lin = np.where(st <= 0.04045, st / 12.92, np.power((st + 0.055) / 1.055, 2.4))
    lin = np.where(p < 0, p, lin)
    return np.minimum(rl.luma(lin) * REF, PEAK)


def shoulder_to(Y, knee, top, H):
    """Identity to `knee`; log roll-off landing `top` on H (slope 1 at the knee)."""
    from scipy import optimize
    if top <= H:
        return Y
    span, room = top - knee, H - knee
    a = optimize.brentq(lambda a: room * a / np.log1p(a * span) - 1.0, 1e-9, 1e9)
    return np.where(Y > knee, knee + room * np.log1p(a * np.maximum(Y - knee, 0)) / np.log1p(a * span), Y)


def styled(Y):
    """The display contrast curve on luminance below white, slope-continuous straight line above."""
    x = np.where(Y <= 0.0031308, Y * 12.92, 1.055 * np.power(np.maximum(Y, 0), 1 / 2.4) - 0.055)
    st = np.where(x <= 1.0, x + (x * x * (3 - 2 * x) - x) * C, 1.0 + (x - 1.0) * (1 - C))
    return np.where(st <= 0.04045, st / 12.92, np.power((st + 0.055) / 1.055, 2.4))


ys_p, ys_b, sdr_b, hdr_b = [], [], [], []
top = S['top'] * S['gain']
for y0 in range(0, m.H, 512):
    y1 = min(m.H, y0 + 512)
    k = mt.rows(y0, y1)[::4, ::4] > 0.5
    v = np.asarray(m.px[y0:y1:4, ::4], np.float32)
    ys_p.append(present_nits(m.place(v))[k])
    pb = pipe.deveil(v, S['ped'], S['sy']) * np.float32(S['gain'])
    Y = np.maximum(rl.luma(pb), 0)[k]
    ys_b.append(Y)
ys_p, Y = np.concatenate(ys_p), np.concatenate(ys_b)
# proposed: SDR (H = 1, knee 0.5) and HDR (H = 4.93, knee 1.0), same contrast curve below the knee
sdr = styled(pipe.log_shoulder(Y, 0.5, top)) * REF
# for HDR the curve runs on the shouldered value scaled so that white keeps its code: style below 1, linear above
yh = shoulder_to(Y, 1.0, top, H / (1 - C) if False else top if top < H else H * 1.0 + 0.0, H) if False else shoulder_to(Y, 1.0, top, H)
hdr = np.where(yh <= 1.0, styled(np.minimum(yh, 1.0)), yh) * REF
pct = [50, 90, 99, 99.9, 99.99, 100]
res = {'name': name, 'reference_white': REF, 'peak': PEAK,
       'present_hdr_nits': dict(zip(map(str, pct), np.percentile(ys_p, pct).round(2).tolist())),
       'proposed_sdr_nits': dict(zip(map(str, pct), np.percentile(sdr, pct).round(2).tolist())),
       'proposed_hdr_nits': dict(zip(map(str, pct), np.percentile(hdr, pct).round(2).tolist())),
       'present_share_over_203': float((ys_p > REF).mean()), 'present_share_at_peak': float((ys_p >= PEAK * 0.999).mean()),
       'proposed_hdr_share_over_203': float((hdr > REF).mean())}
print(name, 'subject luminance in nits at percentiles', pct)
for kx in ('present_hdr_nits', 'proposed_sdr_nits', 'proposed_hdr_nits'):
    print('  %-18s %s' % (kx, ' '.join('%8.2f' % res[kx][str(p)] for p in pct)))
print('  present: over 203 nits %.4f of the subject, at the 1000 nit clip %.5f; proposed HDR over 203: %.4f'
      % (res['present_share_over_203'], res['present_share_at_peak'], res['proposed_hdr_share_over_203']))
# gain map: log2(hdr / sdr) on a native tile with many glints, stored at 1/2 and 1/4 size in 8 bits
g = np.log2(np.maximum(hdr, 1e-6) / np.maximum(sdr, 1e-6))
res['gain_stops'] = {'max': float(g.max()), 'share_over_0.1': float((g > 0.1).mean()), 'share_over_1': float((g > 1).mean())}
print('  gain map (stops): max %.2f; over 0.1 stop on %.4f of the subject, over 1 stop on %.4f' % (g.max(), (g > 0.1).mean(), (g > 1).mean()))
tiles = {'scarab': (5632, 2816), 'bfly8': (6400, 2304)}
x, y = tiles.get(name, (m.W // 2, m.H // 2))
v = m.crop(x, y, 1024, 1024)
pb = pipe.deveil(v, S['ped'], S['sy']) * np.float32(S['gain'])
Yt = np.maximum(rl.luma(pb), 1e-9)
s_t = styled(pipe.log_shoulder(Yt, 0.5, top))
yh = shoulder_to(Yt, 1.0, top, H)
h_t = np.where(yh <= 1.0, styled(np.minimum(yh, 1.0)), yh)
gt = np.log2(np.maximum(h_t, 1e-9) / np.maximum(s_t, 1e-9))
gmax = float(np.log2(H)) + 0.6
rows = {}
for f in (1, 2, 4):
    q = gt if f == 1 else gt.reshape(1024 // f, f, 1024 // f, f).mean((1, 3))
    q8 = np.round(np.clip(q / gmax, 0, 1) * 255) / 255 * gmax
    back = q8 if f == 1 else ndi.zoom(q8, f, order=1)
    rec = s_t * np.exp2(back)
    e = rl.srgb_encode(np.clip(rec / H, 0, 1)) - rl.srgb_encode(np.clip(h_t / H, 0, 1))  # a perceptual-ish code of the HDR rendition
    from numpy import log10
    pq = lambda n: ((0.8359375 + 18.8515625 * (np.clip(n, 0, 1e4) / 1e4) ** 0.1593017578125) / (1 + 18.6875 * (np.clip(n, 0, 1e4) / 1e4) ** 0.1593017578125)) ** 78.84375
    ep = (pq(rec * REF) - pq(h_t * REF)) * 1023
    rows[str(f)] = {'pq_code_rms': float(np.sqrt((ep ** 2).mean())), 'pq_code_p999': float(np.percentile(np.abs(ep), 99.9)), 'pq_code_max': float(np.abs(ep).max())}
    print('  gain map at 1/%d size, 8 bit: HDR rendition error %.2f PQ codes (10 bit) rms, p99.9 %.1f, max %.1f' % (f, rows[str(f)]['pq_code_rms'], rows[str(f)]['pq_code_p999'], rows[str(f)]['pq_code_max']))
res['gain_map_tile'] = {'x': x, 'y': y, 'by_reduction': rows}
out = pathlib.Path(__file__).resolve().parent / 'results'
(out / ('hdr-%s.json' % name)).write_text(json.dumps(res, indent=1))
