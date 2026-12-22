"""Review of qf-closeupp0: finished light against master light, place by place, and what the ground key takes away.
python -I fadeprobe.py"""
import json, sys
import cv2, numpy as np, tifffile
sys.path.insert(0, 'C:/strehl-scratch/impl/wt/qf-closeupp0/experiments/quality-fixes-2026-12-18/qf-closeupp0/scripts')
import pairs as P
L = 'C:/strehl-scratch/impl/wt/qf-closeupp0/experiments/quality-fixes-2026-12-18/qf-closeupp0/tables/'
S = 'C:/strehl-scratch/impl/qf-review-closeupp0/runs/'
Ms = {k: np.array(json.load(open(L + 'reg-survey-%s.json' % k))['M_close_to_wide']) for k in ('published', 'night11')}
A = {'published': ('C:/Users/chris/Pictures/Strehl/strehl-1797683000194-2892-1/master.tiff', 'D:/edited/macro/insects/glitter-weevil-result-HDR (4).avif', 105),
     'survey': (S + 'svpf/master.tiff', S + 'svpf/own.avif', 300), 'night11': ('C:/strehl-scratch/impl/qf-review-step34/runs/s17-s4/master.tiff', S + 'n11/own.avif', 294)}
D = {k: (tifffile.imread(v[0]), P.load(v[1]), v[2]) for k, v in A.items()}
print('place: median and mean green of the master; share of px whose finished light is under 0.05 nits (exactly black); median finished nits, green')
for line in open(__import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__))) + '/tables/blind-places.txt'):
    if line.startswith('#') or not line.strip(): continue
    n, x, y = line.split()[:3]
    for k, (m, f, h) in D.items():
        q = Ms[k] @ [float(x), float(y), 1] if k in Ms else (int(x), int(y))
        c = np.s_[max(int(q[1]) - h, 0):int(q[1]) + h, max(int(q[0]) - h, 0):int(q[0]) + h]
        a, b = m[c], f[c]
        print('%-13s %-10s master G median %.5f mean %.5f | finished: under 0.05 nits %.2f, exactly 0 %.2f, median %.3f mean %.3f | mean finished over master %.1f' % (n, k, np.median(a[..., 1]), a[..., 1].mean(),
              (b.max(-1) < .05).mean(), (b.max(-1) <= 0).mean(), np.median(b[..., 1]), b[..., 1].mean(), b[..., 1].mean() / a[..., 1].mean()))
