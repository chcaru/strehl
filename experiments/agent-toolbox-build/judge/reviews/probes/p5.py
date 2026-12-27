# how far the windows' own merge stands from the first master after the one matrix
import sys, types, pathlib, numpy as np
import bench; J = sys.modules['bench.judge']
S3 = pathlib.Path('G:/strehl-work/tb3-window/store3'); MW = pathlib.Path('G:/strehl-work/qf-pitcard/whole')
def fit(ws, name):
    S = J._photograph(MW/name/'master.tiff'); p = types.SimpleNamespace(names=['a','b'], base=types.SimpleNamespace(S=S))
    a, b = J._samples(J._window(S3/ws, S.size).wide, p)
    s = 1/np.maximum(a.mean(-1, keepdims=True), 5); use = np.ones(len(a), bool)
    for _ in range(6):
        m = np.linalg.lstsq((a*s)[use], (b*s)[use], rcond=None)[0]; d = np.abs(a@m-b).max(-1)/np.maximum(b.mean(-1),1e-6); use = d <= np.quantile(d,.6)
    e = (a@m-b)/np.maximum(b.mean(-1,keepdims=True),1e-6)
    lv = b.mean(-1); q = np.quantile(lv, (0,.25,.5,.75,1))
    print(f'{ws[:8]:<9} {name:<16} median of the largest colour {np.median(d):.3f}; signed medians', np.round(np.median(e,0),3), 'by light quarter', [round(float(np.median(d[(lv>=q[k])&(lv<=q[k+1])])),3) for k in range(4)], len(a))
for ws, names in (('beetle', ('beetle-unset','beetle-cure')), ('dragonfly', ('dragonfly-unset','dragonfly-cure')), ('scarab', ('scarab-unset','scarab-cure','scarab-cure3')), ('300be2a2eb35247acef07706', ('scarab-unset',)), ('0d51e8906c6fe35784abf9c0', ('scarab-unset',))):
    for n in names: fit(ws, n)
