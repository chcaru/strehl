"""The two shots of each of the twelve places, finished without the layer. s-shots.py <subject> <arm>"""
import os; os.environ.setdefault('OPENBLAS_NUM_THREADS', '4'); os.environ.setdefault('OMP_NUM_THREADS', '4')
from fin import *
n, a = sys.argv[1:]; F = ME/'fin'/n; w = window(n); X, Y = w.where(0, 0); L = json.loads((ME/f'work/twelve-{n}-{a}.json').read_text()); R, H_ = 75, 32; h, wd = w.whole.shape[:2]
todo = [(i, k, min(max(o['x']-X, H_), wd-H_), min(max(o['y']-Y, H_), h-H_), o[k+'_shot']) for i, o in enumerate(L) for k in ('line', 'layer')]
while todo:
    now = []
    for t in list(todo):
        if all(max(abs(t[2]-z[2]), abs(t[3]-z[3])) > 2*R+4 for z in now): now.append(t); todo.remove(t)
    l = np.array(w.whole)
    for i, k, x, y, p in now: s = np.s_[max(y-R, 0):y+R, max(x-R, 0):x+R]; l[s] = np.asarray(w.planes[p])[s]
    f = run(w, n, {'STREHL_GLINT_LAYER': 'off'}, light=l)
    for i, k, x, y, p in now: np.save(F/f's-{a}-{i}-{k}.npy', f.light[y-H_:y+H_, x-H_:x+H_].astype(np.float32))
print(n, a, 'done')
