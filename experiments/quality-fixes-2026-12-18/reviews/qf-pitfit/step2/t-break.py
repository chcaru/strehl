"""A shot that changes, or goes, between the two reads. The files are hard links to my copies: only the link is exchanged."""
import os, shutil; from made import *
def links(made):
    d = H / 'made-mut'; shutil.rmtree(d, ignore_errors=True); (d / 'made').mkdir(parents=True); src = H / 'made' / made
    for f in (src / 'made').iterdir(): os.link(f, d / 'made' / f.name)
    shutil.copy(src / 'map.txt', d); return d
def case(made, name, what, shot, other=None, when='folded          :', env={}):
    d = links(made); f = d / 'made' / f'shot-{shot:04}.ARW.straw'; done = []
    if other: os.link(H / 'made' / made / 'made' / f'shot-{other:04}.ARW.straw', d / 'swap')
    def hook(line, p):
        if when in line and not done:
            done.append(1)
            for i in range(200):
                try: os.replace(d / 'swap', f) if other else os.unlink(f); done.append('after %d tries' % i); break
                except OSError as e: time.sleep(.01); done[0] = str(e)
    r = stack('s2', made, 'break-' + name, PITS | env, hook=hook, folder=d)
    print(name, '|', what, '| exit', r[0], '| exchanged', done, '| files left:', sorted(r[4]), '|', [x[:330] for x in r[1] if 'came out' in x or 'Error' in x or 'error' in x.lower() and 'summed' not in x][-4:], flush=True)
case('short', 'short-mid', 'a short exposure of plane 10 becomes that of plane 12', 113, 137)
case('short', 'short-mid-gone', 'a short exposure of plane 10 is gone', 113)
case('short', 'shorter-mid', 'the shortest of plane 6 becomes that of plane 12', 69, 141)
case('short', 'unplaced', 'a shot of the plane that is not placed (21) is gone: nobody reads it', 241)
case('short', 'early', 'a base shot of plane 1 becomes that of plane 3', 1, 25)
