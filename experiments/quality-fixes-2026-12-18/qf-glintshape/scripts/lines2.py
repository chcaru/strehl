"""The ground in rings (12 DN) and torn rims, by the pit lane's own scripts.  python lines2.py <window> <name> ..."""
import sys, os
W, names = sys.argv[1], sys.argv[2:]; os.environ['WIN'] = W; import replay as r, runpy
for n in names:
    if not (r.G / f'out/v-{n}.npy').exists(): os.link(r.G / f'v-{n}.npy', r.G / f'out/v-{n}.npy')
for m in ('ring12', 'rims'): sys.argv = [m, *(f'v-{n}' for n in names)]; print('==', m, flush=True); runpy.run_module(m, run_name='__main__')
