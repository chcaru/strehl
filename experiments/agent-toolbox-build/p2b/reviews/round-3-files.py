"""Part c from outside, by the small program and the bench's own writer of a layer's file: who lays a layer?

  python round-3-files.py <strehl-history> <fresh folder>

Every photograph is made. The checks of forged lines are the reviewer's own (`signed`).
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import tifffile

WT = next((p for p in Path(__file__).resolve().parents if (p / 'scripts/bench').is_dir()), None) or Path('C:/strehl-scratch/impl/wt/tb-review-p2b')
sys.path.insert(0, str(WT / 'scripts'))
os.environ['BENCH_HISTORY'] = sys.argv[1]
from bench import history as bh                                                             # noqa: E402

PROGRAM, OUT = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
OUT.mkdir(parents=True)
W, H = 300, 200
SLIDERS = bh.SLIDERS
PLAIN = {'version': 1, 'global': {k: 0.0 for k in SLIDERS}, 'regions': [],
         'hdr': {'reference_white_nits': 203.0, 'peak_nits': 1000.0, 'quality': 90, 'speed': 6}}
EDITS, FILE, KEPT = OUT / 'made.strehl-edits.json', OUT / 'made.strehl-history.jsonl', OUT / 'made.strehl-history'
bad = []


def ok(what, good, more=''):
    print(f'{"ok  " if good else "FAIL"} {what}{": " if more != "" else ""}{more}', flush=True)
    bad.extend([] if good else [what])


def ask(call, person=False, on=True, **more):
    env = {k: v for k, v in os.environ.items() if k != 'STREHL_EDIT_HISTORY'} | ({'STREHL_EDIT_HISTORY': 'on'} if on else {})
    run = subprocess.run([str(PROGRAM), *(['--person'] if person else [])], text=True, encoding='utf-8', env=env,
                         capture_output=True, input=json.dumps({'call': call, 'edits': str(EDITS)} | more))
    return json.loads(run.stdout)


def end(now):
    return {'seen': now['last'], 'seen_check': now['check'], 'from': now['last'], 'from_check': now['check']}


def signed(line):
    body = json.dumps({k: v for k, v in line.items() if k != 'check'}, separators=(',', ':'), ensure_ascii=False)[:-1]
    return f'{body},"check":"{hashlib.sha256(body.encode()).hexdigest()[:16]}"}}'


def fresh(word=True):
    for p in OUT.glob('*'):
        shutil.rmtree(p) if p.is_dir() else p.unlink()
    EDITS.write_text(json.dumps(PLAIN), 'utf-8')
    if word:                                                # what a desktop that keeps number 2 leaves (since the fourth round)
        (OUT / 'strehl-keeps.json').write_text('{"format": 1, "settings_number": 2}', 'utf-8')
    y, x = np.mgrid[:H, :W]
    tifffile.imwrite(OUT / 'made.tiff', np.stack([x * 90, y * 90, x * 0 + 9000], -1).astype('u2'), photometric='rgb')


def pixels(light=.5, name='pixels', side=40):
    file = OUT / name
    a = np.zeros((side, side, 3), 'f4') + light
    bh._write_layer(file, a, np.ones((side, side), 'f4'), (20, 30), (W, H), 0, 'before')
    return file


def lay(marks=('drawn',), on=True, **more):
    now = ask('begin', on=on)
    return ask('layer', on=on, by={'kind': 'agent', 'name': 'agent r'}, file=str(pixels()), marks=list(marks), **end(now), **more)


def lines():
    return [json.loads(t) for t in FILE.read_text('utf-8').splitlines()]


def stands():
    got = ask('settings')
    return (got.get('settings') or {}).get('layers', []), got


print('1. its own call')
fresh()
got = lay()
layers, now = stands()
ok('it lays one', [x['marks'] for x in layers] == [['drawn']] and now['settings']['version'] == 2)
line = lines()[-1]
print('    the line:', json.dumps({k: line[k] for k in ('do', 'kind', 'changes', 'marks', 'needs') if k in line})[:400])
got = lay(on=False)
ok('without the setting it is refused', 'STREHL_EDIT_HISTORY' in str(got.get('refused')), got.get('refused'))
for marks in (['captured'], ['nice'], ['Drawn'], ['drawn', 'toned', 'drawn']):
    got = lay(marks)
    print(f'    marks {marks}:', got.get('refused') or [x['marks'] for x in got['settings']['layers']][-1])

print('2. the general calls')
for call, more in (('record', {'kind': 'layer', 'what': {'light': 'an array'}, 'marks': ['drawn']}),
                   ('record', {'kind': 'Layer', 'what': {}, 'marks': ['drawn']}),
                   ('record', {'kind': 'merge', 'what': {}}), ('try', {'kind': 'layer', 'what': {}, 'marks': ['drawn']})):
    for person in (False, True):
        fresh()
        lay()
        at = ask('begin', person)
        got = ask(call, person, **more, **end(at), **({} if person else {'by': {'kind': 'agent', 'name': 'agent r'}}))
        print(f'    {call} kind {more["kind"]!r} by {"the person" if person else "an agent"}:', got.get('refused') or f'line {got["done"]["lines"]}')
        ok(f'{call} {more["kind"]} {person}: the layers are as they were', len(stands()[0]) == 1)
for what in ('one more', 'other marks', 'other strength', 'gone'):
    fresh()
    lay()
    at = ask('begin')
    s = json.loads(json.dumps(at['settings']))
    if what == 'one more':
        s['layers'].append(s['layers'][0] | {'id': '9'})
    if what == 'other marks':
        s['layers'][0]['marks'] = ['toned']
    if what == 'other strength':
        s['layers'][0]['strength'] = .1
    if what == 'gone':
        s = {k: v for k, v in s.items() if k != 'layers'} | {'version': 1}
    got = ask('step', settings=s, by={'kind': 'agent', 'name': 'agent r'}, **end(at))
    print(f'    step, {what}:', got.get('refused') or got['done'])
    ok(f'step, {what}: the layer is as it was', stands()[0] == at['settings']['layers'])

print('3. a line by hand')


def forged(change, sign=True):
    """The layer's own line once more under the next number, changed."""
    fresh()
    lay()
    t = FILE.read_text('utf-8').splitlines()
    last = json.loads(t[-1])
    n = last['n'] + 1
    new = json.loads(json.dumps(last)) | {'n': n, 'prev': last['check']}
    new['changes'][0]['at'] = f'/layers/{n}'
    new['changes'][0]['now']['id'] = str(n)
    change(new)
    text = signed(new)
    if not sign:
        text = text.replace('"drawn"', '"toned"')
    FILE.write_bytes(('\n'.join([*t, text]) + '\n').encode())
    layers, got = stands()
    return n, layers, got


def captured(line):
    line['marks'] = ['captured']
    line['changes'][0]['now']['marks'] = ['captured']


def invented(line):
    line['marks'] = ['taken with the camera as it is']
    line['changes'][0]['now']['marks'] = ['taken with the camera as it is']


for name, change, sign in (('its check wrong', lambda l: None, False), ('its check right', lambda l: None, True),
                           ('its check right, marked captured', captured, True), ('its check right, a mark of its own', invented, True),
                           ('its check right, other marks in the layer than in the line', lambda l: l.update(marks=['toned']), True),
                           ('its check right, no word of its own kind', lambda l: l.update(kind='settings'), True),
                           ('its check right, no needs', lambda l: l.pop('needs'), True),
                           ('its check right, another step\'s name', lambda l: l['changes'][0]['now'].update(id='1'), True)):
    n, layers, got = forged(change, sign)
    print(f'    {name}: laid {str(n) in [x["id"] for x in layers]}, marks {[x["marks"] for x in layers]}, read_only {str(got.get("read_only"))[:120]}, '
          f'noticed {got.get("noticed")}, {str(got.get("refused"))[:120]}')
n, layers, got = forged(captured)
ok('a hand-written line cannot give a layer the word "captured", or it is said',
   not any('captured' in x['marks'] for x in layers) or got.get('noticed'), [x['marks'] for x in layers])
n, layers, got = forged(invented)
ok('nor a word that is none', not any('taken' in x['marks'][0] for x in layers) or got.get('noticed'))

print('4. a settings file by hand')
for marks, there in ((['drawn'], True), (['drawn'], False), (['captured'], True), (['nice'], True)):
    fresh()
    file = pixels()
    sha = hashlib.sha256(file.read_bytes()).hexdigest()
    if there:
        KEPT.mkdir()
        shutil.copy(file, KEPT / sha)
    EDITS.write_text(json.dumps(PLAIN | {'version': 2, 'layers': [
        {'id': '1', 'sha256': sha, 'curve': 'before', 'strength': 1.0, 'marks': marks}]}), 'utf-8')
    first = ask('begin')
    second = ask('begin')
    layers, got = stands()
    print(f'    no history, marks {marks}, its pixels {"there" if there else "not there"}: first {str(first.get("refused"))[:140]}; '
          f'then {str(second.get("refused"))[:140]}; layers {[x["marks"] for x in layers]}, noticed {got.get("noticed")}, '
          f'by {[l["by"] for l in lines()][-1] if FILE.exists() else None}')
    ok(f'    a layer that was in the settings ({marks}, {there}) stands or is named',
       layers or 'refused' in second or any('layer' in n for n in got.get('noticed') or []))
fresh()
lay()
at = ask('begin')
s = json.loads(json.dumps(at['settings']))
s['layers'][0]['marks'] = ['captured']
s['global']['exposure'] = .5
EDITS.write_text(json.dumps(s), 'utf-8')
got = ask('begin')
print('    with a history, the layer\'s marks changed in the settings:', [x['marks'] for x in got['settings']['layers']], got['settings']['global']['exposure'], got.get('found'), got.get('noticed'))
ok('    the history\'s own marks stand', got['settings']['layers'][0]['marks'] == ['drawn'])

print('4b. more words and forms, by hand (round 4)')


def words(*marks, **more):
    def change(line):
        line['marks'] = list(marks)
        line['changes'][0]['now'] |= {'marks': list(marks)} | more
    return change


for name, change in (('no word at all', words()), ('a word with a space', words('drawn ')), ('in capitals', words('DRAWN')),
                     ('two words, one of them captured', words('drawn', 'captured')), ('strength 7', words('drawn', strength=7.0)),
                     ('strength -1', words('drawn', strength=-1.0)), ('called captured', words('drawn', name='captured light'))):
    n, layers, got = forged(change)
    laid = str(n) in [x['id'] for x in layers]
    print(f'    {name}: laid {laid}, noticed {got.get("noticed")}, {str(got.get("read_only"))[:100]}')
    ok(f'    {name}: not laid, or laid with known words alone', not laid or name == 'called captured', layers[-1:])
fresh()
file = pixels()
sha = hashlib.sha256(file.read_bytes()).hexdigest()
KEPT.mkdir()
shutil.copy(file, KEPT / sha)
one = {'sha256': sha, 'curve': 'before', 'strength': 1.0}
EDITS.write_text(json.dumps(PLAIN | {'version': 2, 'layers': [
    one | {'id': '1', 'marks': ['drawn']}, one | {'id': '2', 'marks': ['nice']}, one | {'id': '3', 'marks': ['toned'], 'sha256': 'ab' * 32}]}), 'utf-8')
first, second = ask('begin'), ask('begin')
layers, got = stands()
print('    three in one file, one good: first', str(first.get('refused'))[:200], '| layers', [x['marks'] for x in layers], '| noticed', got.get('noticed'))
ok('    the good one stands and both others are named', [x['marks'] for x in layers] == [['drawn']]
   and all(w in str(got.get('noticed')) for w in ('nice', 'step 3')))
print('    the settings file has now', [x['marks'] for x in json.loads(EDITS.read_text('utf-8')).get('layers', [])])

print('5. from another photograph')
fresh()
lay()
t, kept = FILE.read_text('utf-8'), {p.name: p.read_bytes() for p in KEPT.iterdir()}
fresh()
a = tifffile.imread(OUT / 'made.tiff')
tifffile.imwrite(OUT / 'made.tiff', a[::-1], photometric='rgb')
FILE.write_text(t, 'utf-8', newline='')
KEPT.mkdir()
[(KEPT / k).write_bytes(v) for k, v in kept.items()]
got = ask('begin')
print('    its whole history copied beside this one:', got.get('refused') or got.get('read_only'))
ok('    another photograph\'s history lays nothing', bool(got.get('refused') or got.get('read_only')))

print('6. the guard')
got = (fresh(), lay())[1]
ok('the settings have number 2 in the same step', json.loads(EDITS.read_text('utf-8'))['version'] == 2)
fresh(word=False)
got = lay()
print('    settings number in the file after a layer that no window saw:', json.loads(EDITS.read_text('utf-8'))['version'])
ok('the call asks whether the installed desktop has the stop', 'installed' in str(got.get('refused')), got.get('refused') or 'it was laid')
print('\n', len(bad), 'fail:', *bad, sep='\n  ')
