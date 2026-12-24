"""Offscreen pictures of the Backdrop tool.   python shots.py <name>..."""
from common import *
case = lambda n: (json.load(open(S / f'rec/new/{n}.strehl-edits.json')), json.load(open(S / f'rec/new/{n}.strehl-key-areas.json')))
def light():
    e, a = case('dfly-keep'); e['backdrop']['key'] = 'light'; e['backdrop']['threshold'] = .9; return e, a
SHOTS = {'panel-1680': ('dfly-keep', 'develop-key-area'), 'keep-marks': ('dfly-keep', 'develop-key-marks'), 'sloppy-marks': ('dfly-sloppy', 'develop-key-marks'),
         'black-marks': ('dfly-black', 'develop-key-marks'), 'light': (light, 'develop-key-area'), 'held': ('dfly-keep', 'develop-key-area'), 'none': ('none', 'develop-key-area'),
         'panel-1280': ('dfly-keep', 'develop-key-area')}
(S / 'shots').mkdir(exist_ok=True)
names = sys.argv[1:] or list(SHOTS)
with held('shots', 10.0):
    for name in names:
        what, over = SHOTS[name]; e, a = what() if callable(what) else (None, None) if what == 'none' else case(what)
        if name == 'held': a['format'] = 9
        B = G / 'shots'; shutil.rmtree(B, ignore_errors=True); run = copy_run(B, 'dragonfly', e, a)
        cat = catalog(G / 'state' / ('shot-%s-%d' % (name, int(time.time()))), B, G / 'exports-shot'); png = S / 'shots' / (name + '.png'); png.unlink(missing_ok=True)
        t = time.time()
        rc, o, err = ctl(NEW, cat.parent / 'ready.json', 'screenshot', '--png', png, '--open-run', run, '--catalog', cat, '--capture-settings', cat.parent / 'capture.json',
                         '--size', '1280x860' if name == 'panel-1280' else '1680x1050', '--theme', 'graphite', '--route', 'develop', '--overlay', over, timeout=280)
        say('shot', name, 'exit', rc, '%.0f s' % (time.time() - t), (o + err)[-300:] if rc else '')
    shutil.rmtree(B, ignore_errors=True)
