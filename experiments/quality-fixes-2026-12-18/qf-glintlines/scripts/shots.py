"""One sharp shot a place, finished without the glint layer. shots.py <subject> x,y,plane ... (the plane's number in the stack)."""
from fin import *
n = sys.argv[1]; out = ME/'fin'/n; w = window(n); X, Y = w.where(0, 0); todo = [tuple(map(int, a.split(','))) for a in sys.argv[2:]]; R = 90; told = {}
while todo:                      # as many places in one finish as do not touch
    now = []
    for q in list(todo):
        if all(max(abs(q[0]-z[0]), abs(q[1]-z[1])) > 2*R+4 for z in now): now.append(q); todo.remove(q)
    l = np.array(w.whole)
    for x, y, k in now: s = np.s_[max(y-Y-R, 0):y-Y+R, max(x-X-R, 0):x-X+R]; l[s] = np.asarray(w.planes[list(w.numbers).index(k)])[s]
    f = run(w, n, {'STREHL_GLINT_LAYER': 'off'}, light=l)
    for x, y, k in now: s = np.s_[max(y-Y-60, 0):y-Y+60, max(x-X-60, 0):x-X+60]; np.save(out/f'shot-{x}-{y}.npy', f.light[s].astype(np.float32)); told[f'{x},{y}'] = k; print('shot', x, y, k, flush=True)
f = out/'shots.json'; told = (json.loads(f.read_text()) if f.exists() else {}) | told; f.write_text(json.dumps(told))
