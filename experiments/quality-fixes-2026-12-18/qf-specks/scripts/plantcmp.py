"""qf-specks: what is left of planted specks in the master, with the switch off and on.

    python -I plantcmp.py <plants csv> <member> <clean master> <out txt> <planted run> [<planted run> ...]

A planted run is a folder with master.tiff and render.log whose map is under work/<name>/. Each speck is carried into
the master through that run's own map (pic.Place); the largest rise over the clean master of any channel
within 3 px, times 15871 (the master's 1 in DN of the base exposure), over what the site was raised by. The master is white
balanced (red 1.78, blue 2.57 times), so shares compare off with on, and not one colour with another. 24 px away the same reading gives chance."""
import glob
import sys
import numpy as np
import tifffile
sys.path.insert(0, __file__.replace('\\', '/').rsplit('/', 1)[0])
import pic
import sp

csvp, member, clean, out = sys.argv[1], int(sys.argv[2]) - 1, sys.argv[3], sys.argv[4]
t = np.genfromtxt(csvp, delimiter=',', names=True)
C = tifffile.imread(clean)[..., :3]
L = []


def say(s):
    L.append(s)
    print(s, flush=True)


for run in sys.argv[5:]:
    run = run.rstrip('/')
    nm = run.rsplit('/', 1)[-1]
    maps = glob.glob(run.rsplit('/runs/', 1)[0] + '/work/' + nm + '/*.warpmap.txt')
    mp = [m for m in maps if open(m, encoding='utf-8').read().count(' placed ') >= 30]
    pic.CFG[nm] = dict(master=run + '/master.tiff', log=run + '/render.log', map=mp[0])
    pl = pic.Place(nm)
    D = tifffile.imread(run + '/master.tiff')[..., :3] - C
    col = sp.colour(t['x'].astype(int), t['y'].astype(int))
    R = np.full((len(t), 2), np.nan)
    for i, r in enumerate(t):
        X, Y = pl.to_master(int(r['plane']), member, r['x'], r['y'])
        for j, (dx, dy) in enumerate(((0, 0), (24, 17))):
            x, y = int(round(X)) + dx, int(round(Y)) + dy
            if 4 < x < sp.W - 4 and 4 < y < sp.H - 4:
                R[i, j] = D[y - 3:y + 4, x - 3:x + 4].max() * 15871
    say('%s, map %s, untouched pixels %.4f' % (nm, mp[0].rsplit('/', 1)[-1].rsplit('\\', 1)[-1], (D == 0).all(2).mean()))
    for g, w in (('dark (under 60 DN)', t['under'] < 60), ('lit', t['under'] >= 60)):
        for s in np.unique(t['dn']):
            for c, cn in enumerate(('red', 'green', 'blue')):
                q = w & (t['dn'] == s) & (col == c) & np.isfinite(R[:, 0])
                if q.any():
                    say('   %-18s %5d DN %-5s %3d planted: left in the master %7.1f DN median, %7.1f at 90 %%, %7.1f most (%.3f of the planted, median); chance %.1f, %.1f at 90 %%' % (
                        g, s, cn, q.sum(), np.median(R[q, 0]), np.percentile(R[q, 0], 90), R[q, 0].max(), np.median(R[q, 0]) / s, np.median(R[q, 1]), np.percentile(R[q, 1], 90)))
open(out, 'w', newline='\n').write('\n'.join(L) + '\n')
