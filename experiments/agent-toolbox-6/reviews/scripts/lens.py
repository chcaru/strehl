import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
# How much of the light on the table moves when the depth map, or the relief from brightness, is left out.
# share moved = half the sum of |A - B| (light x piece of table) over the light of A. Control: A against A with another count of rays.
import os, numpy as np, copy
sys.path.insert(0, 'G:/strehl-work/tb-review-wild2/src/experiments/agent-toolbox-6/falls-through')
sys.dont_write_bytecode = True
import make as M
K = 'G:/strehl-work/tb-wild2/kit/'
for who, tag in (('rainbow beetle', 'cyphogastra'), ('green scarab', 'scarab')):
    f = lambda s: K + tag + s
    if not os.path.exists(f('-q-colour16.npy')): print(who, 'no quarter file', [x for x in os.listdir(K) if tag in x]); continue
    N = 700
    A = M.Animal(f('-q-colour16.npy'), f('-q-mask-filled.npy'), f('-q-depth.npy'), 0, N); G = M.Glass(A)
    A0 = copy.copy(A); A0.d = None; G0 = M.Glass(A0)
    GB = copy.copy(G); GB.gx, GB.gy = G.gx - G.fx, G.gy - G.fy
    GD = copy.copy(G); GD.gx, GD.gy = G.gx - G.zx, G.gy - G.zy
    st = M.Stage(G); _, _, up, high = st.eye; e = st.eye[0]
    g = np.maximum((np.arange(st.h) - up) / high, 1e-3); area = (e / (high * g**3))[:, None]
    one = np.ones(len(G.m), np.float32)
    for az, el in ((0, M.LOW), M.lamp(5.0)[1:3] if len(M.lamp(5.0)) >= 3 else (20, M.LOW)):
        T = lambda X, q=20: M.table(X, st, az, el, one, q)[0].sum(2) * area
        a = T(G); far = lambda b, s=0: round(50 * float(np.abs(M.blur(a.astype(np.float32), s) - M.blur(b.astype(np.float32), s)).sum() / a.sum()) if s else 50 * float(np.abs(a - b).sum() / a.sum()), 1)
        r = {'control: other rays': T(G, 17), 'no depth map (dome from the outline)': T(G0), 'no relief from brightness': T(GB), 'no great form at all': T(GD), 'flat pane': T(G.flat())}
        print(who, 'lamp', round(float(az), 1), round(float(el), 1), 'light kept', {k: round(float(v.sum() / a.sum()), 3) for k, v in r.items()})
        for k, v in r.items(): print('   %-40s moved %5.1f %%   seen through a blur of 3 px %5.1f, of 8 px %5.1f' % (k, far(v), far(v, 3), far(v, 8)), flush=True)
