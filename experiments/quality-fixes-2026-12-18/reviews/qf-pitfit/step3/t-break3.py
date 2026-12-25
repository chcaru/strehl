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
    r = stack('s3', made, 'break-' + name, PITS | env, hook=hook, folder=d)
    print(name, '|', what, '| exit', r[0], '| exchanged', done, '| files left:', sorted(r[4]), '|', [x[:330] for x in r[1] if 'came out' in x or 'Error' in x or 'error' in x.lower() and 'summed' not in x][-4:], flush=True)
FEW = {'STREHL_DECODE_THREADS': '4', 'STREHL_PYRAMID_WORKERS': '2'}
case('bright', 'third-gone', 'a 1/30 s shot of plane 4 is gone', 57, env=FEW)
case('bright', 'third-all4-late', 'a 1/30 s shot of plane 22 is gone', 22 * 12 + 9, env=FEW)
case('bright', 'second-gone', 'a 1/3 s shot of plane 10 is gone', 125, env=FEW)
case('bright', 'base-gone', 'a base shot of plane 10 is gone', 121, env=FEW)
case('bright', 'third-other', 'a 1/30 s shot of plane 4 becomes that of plane 12', 57, 153, env=FEW)
case('bright', 'at-start', 'the 1/30 s shot of plane 4 goes when the first line is said', 57, when='highlights', env=FEW)
