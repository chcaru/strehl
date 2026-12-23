"""Offscreen pictures: shots.py <name>...  Each works on its own copy of the edits (a `head` launch saves the frame).
The big files of runs-a are read through copies made once per photograph in runs-s/<tag>."""
import json
import shutil
import sys

from common import *  # noqa: F403

UI, TODAY = REL / 'strehl-ui.exe', pathlib.Path('C:/strehl-scratch/impl/qf-plate/today-ui.exe')
SHOTS = {      # name: (exe, photograph, plate geometry or crop, args)
    'weevil-open': (UI, 'glitter-weevil', None, ['--route', 'develop', '--crop-tool', 'open']),
    'weevil-head': (UI, 'glitter-weevil', None, ['--route', 'develop', '--crop-tool', 'head']),
    'weevil-other': (UI, 'glitter-weevil', None, ['--route', 'develop', '--crop-tool', 'other-head']),
    'weevil-export': (UI, 'glitter-weevil', 'trial', ['--route', 'export']),
    'weevil-develop': (UI, 'glitter-weevil', 'trial', ['--route', 'develop']),
    'scarab-head': (UI, 'green-gold-scarab', None, ['--route', 'develop', '--crop-tool', 'head']),
    'scarab-other': (UI, 'green-gold-scarab', None, ['--route', 'develop', '--crop-tool', 'other-head']),
    'green-head': (UI, 'green-scarab', None, ['--route', 'develop', '--crop-tool', 'head']),
    'green-other': (UI, 'green-scarab', None, ['--route', 'develop', '--crop-tool', 'other-head']),
    'weevil-unkeyed': (UI, 'glitter-weevil', 'unkeyed', ['--route', 'develop', '--crop-tool', 'open']),
    'pair-new': (UI, 'green-gold-scarab', 'crop', ['--route', 'develop', '--crop-tool', 'open']),
    'pair-today': (TODAY, 'green-gold-scarab', 'crop', ['--route', 'develop', '--clear-to-ground']),
    'pair-turning': (UI, 'green-gold-scarab', 'crop', ['--route', 'develop', '--crop-tool', 'turning=20']),
}
CROP = {'min': [0.24, 0.13], 'max': [0.76, 0.87], 'angle_deg': -20.0}      # the picture turned 20 degrees clockwise
with held('shots', 10.0):
    for name in sys.argv[1:] or SHOTS:
        exe, photo, frame, args = SHOTS[name]
        base = W / 'runs-s' / name
        shutil.rmtree(base, ignore_errors=True)
        run = base / RUN[photo]
        run.mkdir(parents=True)
        for p in (W / 'runs-a' / RUN[photo]).iterdir():
            if p.suffix not in ('.json',) or 'plate' not in p.name:
                shutil.copyfile(p, run / p.name)
        shutil.copyfile(LIB / RUN[photo] / 'result.strehl-edits.json', run / 'result.strehl-edits.json')
        if frame == 'crop':
            e = json.loads((run / 'result.strehl-edits.json').read_text(encoding='utf-8'))
            e['crop'] = CROP
            (run / 'result.strehl-edits.json').write_text(json.dumps(e), encoding='utf-8')
        elif frame in ('trial', 'unkeyed'):
            if frame == 'unkeyed':
                e = json.loads((run / 'result.strehl-edits.json').read_text(encoding='utf-8'))
                e['backdrop']['enabled'] = False
                (run / 'result.strehl-edits.json').write_text(json.dumps(e), encoding='utf-8')
            shutil.copyfile(W / 'runs-a' / RUN[photo] / 'result.strehl-plate.json', run / 'result.strehl-plate.json')
        cat = catalog(W / 'desk' / ('shot-%s-%d' % (name, int(time.time()))), base, W / 'exports-shot')
        png = W / 'shots' / (name + '.png')
        png.parent.mkdir(exist_ok=True)
        png.unlink(missing_ok=True)
        (W / "local").mkdir(exist_ok=True)
        t = time.time()
        rc, o, e = ctl(exe, cat.parent / 'ready.json', 'screenshot', '--png', png, '--open-run', run, '--catalog', cat,
                       '--capture-settings', cat.parent / 'capture.json', '--size', '1680x1050', '--theme', 'graphite', *args, timeout=280)
        say('shot', name, 'exit', rc, '%.0f s' % (time.time() - t), (o + e)[-300:] if rc else '')
        plate = run / 'result.strehl-plate.json'
        if plate.exists():
            say('  plate', plate.read_text(encoding='utf-8')[:400].replace('\n', ' '))
        edits = json.loads((run / 'result.strehl-edits.json').read_text(encoding='utf-8'))
        say('  crop', edits.get('crop'))
        shutil.rmtree(base, ignore_errors=True)
