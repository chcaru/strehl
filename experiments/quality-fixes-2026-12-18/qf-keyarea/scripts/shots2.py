"""Three and six regions in the Adjusting switch, 1280 and 1680 px wide, and candidate 26 with three.   python shots2.py"""
from common import *
e, a = (json.load(open(S / f'rec/new/dfly-keep.strehl-{k}.json')) for k in ('edits', 'key-areas'))
b = json.load(open(S / 'rec/new/dfly-black.strehl-edits.json'))['regions'][1]
e['regions'][0]['name'], e['regions'][1]['name'] = 'Left wing', 'Right wing'
three = e['regions'] + [dict(b, id='region-3', name='Ground')]
six = three + [dict(b, id='region-%d' % i, name=n) for i, n in ((4, 'Head and both eyes'), (5, 'Region 5'), (6, 'The long hairs under the thorax, left of the third leg'))]
a['areas'].append(dict(region='region-3', choice='black'))
SHOTS = {'regions-3-1280': (three, '1280x860', NEW), 'regions-3-1680': (three, '1680x1050', NEW), 'regions-6-1280': (six, '1280x860', NEW), 'regions-6-1680': (six, '1680x1050', NEW)}
with held('shots2', 10.0):
    for name, (r, size, exe) in SHOTS.items():
        if sys.argv[1:] and name not in sys.argv[1:]: continue
        B = G / 'shots2'; shutil.rmtree(B, ignore_errors=True); run = copy_run(B, 'dragonfly', dict(e, regions=r), a)
        cat = catalog(G / 'state' / ('shot-%s-%d' % (name, int(time.time()))), B, G / 'exports-shot'); png = S / 'shots' / (name + '.png'); png.unlink(missing_ok=True)
        rc, o, err = ctl(exe, cat.parent / 'ready.json', 'screenshot', '--png', png, '--open-run', run, '--catalog', cat, '--capture-settings', cat.parent / 'capture.json',
                         '--size', size, '--theme', 'graphite', '--route', 'develop', '--overlay', 'develop-key-area', timeout=280)
        say('shot', name, 'exit', rc, (o + err)[-300:] if rc else '')
    shutil.rmtree(B, ignore_errors=True)
