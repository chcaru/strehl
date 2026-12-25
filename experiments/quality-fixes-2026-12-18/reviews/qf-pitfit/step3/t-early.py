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
    r = stack(who, made, 'break-' + name, PITS | env, hook=hook, folder=d)
    print(name, '|', what, '| exit', r[0], '| exchanged', done, '| files left:', sorted(r[4]), '|', [x[:330] for x in r[1] if 'came out' in x or 'Error' in x or 'error' in x.lower() and 'summed' not in x][-4:], flush=True)
FEW = {'STREHL_DECODE_THREADS': '4', 'STREHL_PYRAMID_WORKERS': '2', 'STREHL_PYRAMID_PITS': 'off'}
def one(w, name, shots, when):
    global who; who = w; d = links('bright'); done = []
    go = lambda: [os.unlink(d / 'made' / f'shot-{s:04}.ARW.straw') for s in shots]
    if when is None: go(); done.append(1)
    def hook(line, p):
        if when and when in line and not done: go(); done.append(1)
    r = stack(w, 'bright', f'early-{w}-{name}', FEW, hook=hook, folder=d); shutil.rmtree(d)
    print(w, name, '| exit', r[0], done, 'master', r[4].get('master.tiff', ('-',))[0], 'groups', r[4].get('photo.four-shot-groups.json', ('-',))[0]); [print('     ', x[:420]) for x in r[1] if 'left out' in x or x.startswith('highlights')]
    sys.stdout.flush()
L = 18 * 12 + 9
for w in ('main', 's3', 's4'):
    one(w, 'one third at start', [6 * 12 + 9], None); one(w, 'third of 10 planes', [j * 12 + 9 for j in range(10)], None); one(w, 'whole short tier of plane 7', [6 * 12 + 5], None); one(w, 'late', [L], 'highlights      :')
