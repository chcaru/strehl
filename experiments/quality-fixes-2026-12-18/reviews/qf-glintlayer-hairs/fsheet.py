"""Rows of the whole frame's places: off, on, ring; one framing, one tone.  python fsheet.py <subject> <out.png> <half> <zoom> <columns> <list 'off>on'> first last   |  or places x,y"""
import sys, json, numpy as np, cv2, tifffile
from frame import S, U
def put(s, P, H, Z, tag=None):
    F = dict(off=S[s]['off'], on=U.get(s, S[s]['default']), ring=S[s]['ring']); M = {n: tifffile.memmap(f.replace('\\', '/'), mode='r') for n, f in F.items()}; R = []; h, w = M['off'].shape[:2]
    for i, (x, y) in enumerate(P):
        x = min(max(x, H), w - H); y = min(max(y, H), h - H); c = {n: np.asarray(v[y - H:y + H, x - H:x + H]).astype(float) for n, v in M.items()}; r = c['off']; k = .3 / max(np.median(r[..., 1]), 1e-6); md = np.median(r.reshape(-1, 3), 0); wb = .5 + .5 * md.mean() / np.maximum(md, 1e-7); a = []
        for n in c: q = np.maximum(c[n] * wb, 0) * k; g = q @ np.array([.3, .6, .1]); q = np.maximum(.35 * q + .65 * g[..., None], 0); q = (255 * np.minimum(q / (1 + q) * 1.25, 1) ** (1 / 1.8)).astype(np.uint8).repeat(Z, 0).repeat(Z, 1); q = np.pad(q, ((14, 2), (0, 2), (0, 0))); cv2.putText(q, ('%s %d,%d' % (tag[i] if tag else '', x, y) if n == 'off' else '') + ' ' + n, (2, 11), 0, .36, (255, 255, 255), 1); a.append(q)
        R.append(np.pad(np.hstack(a), ((0, 0), (0, 8), (0, 0))))
    return R
if __name__ == '__main__':
    s, out, H, Z, C = sys.argv[1], sys.argv[2], *map(int, sys.argv[3:6])
    if ',' in sys.argv[6]: P = [tuple(map(int, a.split(','))) for a in sys.argv[6:]]; T = None
    else: L = sorted(json.load(open(f'G:/strehl-work/qf-review-pitfit/out/frame-{s}.json'))[sys.argv[6]], key=lambda q: -q[0])[int(sys.argv[7]):int(sys.argv[8])]; P = [(q[3], q[4]) for q in L]; T = ['%d%s%d' % (int(sys.argv[7]) + i, 'L' if q[2] > 0 else 'D', q[1]) for i, q in enumerate(L)]
    R = put(s, P, H, Z, T); 
    while len(R) % C: R.append(np.zeros_like(R[0]))
    cv2.imwrite(out, np.vstack([np.hstack(R[i:i + C]) for i in range(0, len(R), C)])[..., ::-1])
