from base import *
import json
K = json.load(open('kinds.json'))
for n in ('beetle', 'scarab'):
    R = sorted(json.load(open(f'line1-{n}-master.json')), key=lambda r: -r['px']); b = np.load(f'body-{n}-master.npy', mmap_mode='r'); L = np.load(f'lit-{n}-master.npz')['lit']; M = up({'scarab': M0, 'beetle': G + 'qf-c27/masters/black-jewel-beetle/ring-floor-hits/master.tiff'}[n]); H, W = b.shape
    for i in map(int, K[n]['a bite out of plain skin'].split()):
        x, y, w, h = R[i]['box']; c = np.s_[y:y+h, x:x+w]; off = np.asarray(b[c]) == 0; l = L[c].astype(np.float32)
        around = L[max(y-40,0):y+h+40, max(x-40,0):x+w+40].astype(np.float32); print(n, i, 'at', R[i]['x'], R[i]['y'], 'box', w, h, 'light in the bite, steps over ground: median %.0f, least %.0f, most %.0f' % tuple(np.percentile(l[off], [50, 1, 99])), 'lightest near by %.0f' % around.max(), 'its true light over the frame-dark %.0f' % (np.asarray(M[c]).max(-1)[off].mean() * 14848))
