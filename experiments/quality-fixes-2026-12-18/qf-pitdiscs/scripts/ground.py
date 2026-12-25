import numpy as np, replay as r, cv2
from scipy import ndimage as nd
g=np.load(r.G/'out/my-rule.npy')[...,1]; s=nd.gaussian_filter(g,6); print('corner means', g[:200,-300:].mean(), g[300:380,-200:].mean())
for t in (4,6,8,12,20,30):
    lab,n=nd.label(s<t); c=np.bincount(lab.ravel()); print(t, 'corner label', lab[5,-5], 'size', c[lab[5,-5]] if lab[5,-5] else 0, 'share dark in all', (s<t).mean())
np.set_printoptions(linewidth=200,suppress=True); print(np.round(s[::60, 1700::60]).astype(int)[:20])
