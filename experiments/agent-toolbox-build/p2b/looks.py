"""Screenshots of the list of steps, on the made photograph of exercise.py.

python looks.py <strehl-ui.exe> <strehl-history.exe> <folder of an exercise that ran> <fresh folder>
"""
import json, os, shutil, subprocess, sys
from pathlib import Path

EXE, HISTORY, FROM, OUT = (Path(a).resolve() for a in sys.argv[1:5])
CTL = Path(__file__).resolve().parents[3] / 'scripts/strehl-control.py'
OUT.mkdir(parents=True)
for d in ('local', 'roaming', 'cache', 'tmp', 'library'):
    (OUT / d).mkdir()
shutil.copytree(FROM / 'source', OUT / 'source')
(OUT / 'run').mkdir()
for n in ('result.tiff', 'render.log'):
    shutil.copy(FROM / 'run' / n, OUT / 'run' / n)
(OUT / 'capture.json').write_text('{}')
source = OUT / 'source' / 'made-1.ARW'
catalog = json.loads((FROM / 'projects.json').read_text())
run = next(r for r in catalog['runs'])
run |= {'directory': str(OUT / 'run'), 'source': str(OUT / 'source'), 'output': str(OUT / 'run/result.tiff'),
        'log': str(OUT / 'run/render.log'),
        'sources': [{'path': str(source), 'bytes': source.stat().st_size, 'modified_ns': source.stat().st_mtime_ns}]}
(OUT / 'projects.json').write_text(json.dumps({'layout': {}, 'nodes': [], 'selected': None, 'next_node_id': 1, 'runs': [run]}))
EDITS = OUT / 'run/result.strehl-edits.json'
PLAIN = json.loads((FROM / 'run/result.strehl-edits.json').read_text())
PLAIN['global'] = {k: 0.0 for k in PLAIN['global']}
EDITS.write_text(json.dumps(PLAIN))


def bench(call, person=False, **more):
    got = json.loads(subprocess.run([str(HISTORY), *(['--person'] if person else [])], text=True, capture_output=True,
                                    encoding='utf-8', input=json.dumps({'call': call, 'edits': str(EDITS)} | more)).stdout)
    assert 'refused' not in got, got
    return got


def step(change, by=None, name='', why=''):
    now = bench('begin', by is None)
    change(now['settings'])
    end = {'seen': now['last'], 'seen_check': now['check'], 'from': now['last'], 'from_check': now['check']}
    who = {'by': {'kind': 'agent', 'name': by}} if by else {}
    return bench('step', by is None, settings=now['settings'], name=name, why=why, **end, **who)['last']


def region(kind, name, box, **more):
    def change(s):
        s['regions'].append({'id': name.replace(' ', '-'), 'name': name, 'shape': {'kind': kind} | (
            {'center': [.5, .5], 'radius': [.29, .27]} if kind == 'ellipse' else {'min': box[:2], 'max': box[2:]}),
                             'feather': 0.04, 'enabled': True, 'note': '', 'adjustments': {'exposure': 0.0}} | more)
    return change


def slider(**to):
    return lambda s: s['global'].update(to)


def noon():
    """The same lines with made times from noon on, checked anew: a picture for the record tells no time."""
    import hashlib, re, datetime
    start = int(datetime.datetime.now().replace(hour=12, minute=0, second=0).timestamp())
    path, new, out = EDITS.with_name('result.strehl-history.jsonl'), {}, []
    for i, line in enumerate(path.read_text('utf-8').splitlines()):
        line = re.sub(r'"at":\d+', f'"at":{start + 420 * i}', line, count=1)
        for a, b in new.items():
            line = line.replace(a, b)
        body, old = line.rsplit(',"check":"', 1)
        old = old[:16]
        new[old] = hashlib.sha256(body.encode()).hexdigest()[:16]
        out.append(body + ',"check":"' + new[old] + '"}')
    path.write_text('\n'.join(out) + '\n', 'utf-8', newline='\n')
    bench('settings')


def shot(name, on=True, size='1440x940'):
    env = {k: v for k, v in os.environ.items() if not k.startswith('STREHL_')}
    env |= {'LOCALAPPDATA': str(OUT / 'local'), 'APPDATA': str(OUT / 'roaming'), 'STREHL_CACHE_DIR': str(OUT / 'cache'),
            'TEMP': str(OUT / 'tmp'), 'TMP': str(OUT / 'tmp')} | ({'STREHL_EDIT_HISTORY': 'on'} if on else {})
    r = subprocess.run([sys.executable, '-I', str(CTL), '--exe', str(EXE), 'screenshot', '--open-run', str(OUT / 'run'),
                        '--catalog', str(OUT / 'projects.json'), '--capture-settings', str(OUT / 'capture.json'), '--output-dir',
                        str(OUT / 'library'), '--route', 'develop', '--overlay', 'develop-steps', '--size', size, '--png',
                        str(OUT / f'{name}.png')], capture_output=True, text=True, env=env)
    print(name, r.returncode, r.stdout[-300:] if r.returncode else '')


step(slider(exposure=0.25))
step(slider(shadows=14.0), 'night agent', why='the legs were lost in the ground')
step(region('ellipse', 'the shell', [0.2, 0.2, 0.8, 0.8], adjustments={'exposure': -0.3}), 'night agent', 'calm the shell',
     'its middle was brighter than the legs')
tint = step(slider(tint=6.0), 'colour agent', 'warmer green', 'the lamp is cold')
step(region('rectangle', 'left legs', [0.05, 0.1, 0.3, 0.6], source_range={'first': 40, 'last': 58}), 'night agent',
     'left legs from planes 41 to 59', 'they were taken from behind the body')
step(slider(contrast=12.0))
bench('undo', True, number=tint, why='the green was right before')
noon()
shot('steps')
shot('off', on=False)
lines = EDITS.with_name('result.strehl-history.jsonl')
text = lines.read_text('utf-8')
lines.write_text(text.replace('"n":3', '"n":three', 1), 'utf-8')
shot('damaged')
