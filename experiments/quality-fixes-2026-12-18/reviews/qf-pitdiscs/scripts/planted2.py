"""The planted window through the replay of cure 2: the floors beside made glints, and nine made hairs whose truth is known."""
import json, numpy as np, replay as r, blocks as b, crops
P = json.load(open(r.HOME / 'run/plant.json')); w0 = r.bench.Window(r.HOME / 'store/beetle').wide; w1 = r.window(); A = {n: np.load(r.G / f'out/{f}.npy')[..., 1] for n, f in (('today', 'my-rule'), ('cure 2', 'v-c2'), ('cure 3', 'v-c3'), ('64 px names', 'v-by5'))}; x0, y0 = w0.where(0, 0)
E = np.load(r.HOME / 'run/planted/engine-rule.npz')['light'][..., 1]; print('replay against the engine on this window: 99 %% %.3f DN, largest %.2f' % (np.quantile(np.abs(E - A['today'])[::2, 1::2], .99), np.abs(E - A['today']).max()))
def tm(v, q, m): f, g = b.fine(np.ascontiguousarray(v))[m], b.fine(np.ascontiguousarray(q))[m]; return f.std() / g.std(), np.corrcoef(f, g)[0, 1]
yy, xx = np.mgrid[-100:100, -100:100]
for x in P:
    i, j = x['floor']; s = np.s_[i - 100:i + 100, j - 100:j + 100]; floor = w0.planes[x['plane']][..., 1][s]
    if x['kind'] == 'rim': m = np.hypot(yy, xx) < 14; print('floor beside a made glint at', (x0 + j, y0 + i), ' '.join('%s %.2f %.2f;' % (n, *tm(v[s], floor, m)) for n, v in A.items()))
    if x['kind'] == 'hair':
        u, v_ = yy * np.sin(x['angle']) + xx * np.cos(x['angle']), -yy * np.cos(x['angle']) + xx * np.sin(x['angle']); on = (np.abs(v_) < x['wide'] / 2 - .4) & (np.abs(u) < 50); near = (np.abs(v_) > x['wide'] / 2 + 2) & (np.abs(v_) < x['wide'] / 2 + 14) & (np.abs(u) < 50); bg = floor[near].mean()
        print('hair at %s, %d px wide, %2d planes nearer, light %3.0f on %3.0f | contrast kept: %s | the floor 2 to 14 px beside it: %s' % ((x0 + j, y0 + i), x['wide'], x['nearer'], x['light'], bg, ' '.join('%s %.2f;' % (n, (v[s][on].mean() - v[s][near].mean()) / (x['light'] - bg)) for n, v in A.items()), ' '.join('%s %.2f %.2f;' % (n, *tm(v[s], floor, near)) for n, v in A.items())))
hs = [x for x in P if x['kind'] == 'hair']; crops.sheet([(x0 + x['floor'][1], y0 + x['floor'][0], [x['plane'] - x['nearer'], x['plane']]) for x in hs[:6]], r.G / 'hairs.png', arms=('my-rule', 'v-c2', 'v-by5'), h=40)
