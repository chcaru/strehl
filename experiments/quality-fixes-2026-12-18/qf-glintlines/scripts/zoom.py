"""Some of line S's places, larger: line shot, layer shot, layer off, without, with; 6x, three tones. zoom.py <subject> <arm> <out> i ..."""
from judge import *
n, a, out = sys.argv[1:4]; L = json.loads((ME/f'work/twelve-{n}-{a}.json').read_text()); X, Y = org(n); rows = []; H_ = 32; p = arr(n, a)
for i in map(int, sys.argv[4:]):
    o = L[i-1]; x, y = o['x']-X, o['y']-Y; x, y = min(max(x, H_), p.shape[1]-H_), min(max(y, H_), p.shape[0]-H_); s = np.s_[y-H_:y+H_, x-H_:x+H_]; c = np.s_[8:56, 8:56]
    V = [(f"line shot {o['line_shot']}", np.load(FIN/n/f's-{a}-{i-1}-line.npy')), (f"layer shot {o['layer_shot']}", np.load(FIN/n/f's-{a}-{i-1}-layer.npy')), ('layer off', arr(n, 'layer-off')[s]), ('without', p[s]), ('with', arr(n, a+'+guard')[s])]
    ref = np.percentile(p[s][..., 1], 60); hi = np.percentile(p[s][c][..., 1], 99.5)
    for k in (3/(4*ref), 1.6/hi):
        R = []
        for t, v in V: v = np.maximum(np.asarray(v, np.float32)[c], 0)*k; v = np.uint8(255*np.clip(v/(1+.6*v), 0, 1)**(1/2.2)).repeat(6, 0).repeat(6, 1); v = np.pad(v, ((15, 1), (0, 3), (0, 0))).copy(); cv2.putText(v, f'{i} {t}', (2, 12), 0, .42, (255,)*3, 1); R.append(v)
        rows.append(np.hstack(R))
cv2.imwrite(out, np.vstack(rows)[..., ::-1])
