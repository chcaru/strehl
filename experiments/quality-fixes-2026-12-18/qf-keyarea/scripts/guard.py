"""A choice and candidate 26: it saves the photograph and leaves the file alone; then it removes a kept region and gives its name to another
one, as its Duplicate button does. The new build must give that one nothing, say so, and keep the other choices.   python guard.py"""
from common import *
B = G / 'guard'; shutil.rmtree(B, ignore_errors=True); e = json.load(open(S / 'rec/new/dfly-keep.strehl-edits.json')); e['regions'][0]['id'] = 'region-copy-1'
run = copy_run(B / 'runs', 'dragonfly', e); F, E = run / 'result.strehl-key-areas.json', run / 'result.strehl-edits.json'
def regions(d, f): dev = d.snap()[1]['development']; dev['regions'] = f(dev['regions']); d.call({'operation': 'set_develop', 'recipe': dev}); time.sleep(3)
def exposure(d, v): dev = d.snap()[1]['development']; d.call({'operation': 'set_adjustments', 'adjustments': dict(dev['global'], exposure=v)}); time.sleep(3)
def shown(s): return [(a['region'], a['choice']) for a in s['key_areas']['areas']]
def shot(name):
    cat = catalog(G / 'state' / ('guard-%s-%d' % (name, int(time.time()))), B / 'runs', B / 'exports'); png = S / 'shots' / (name + '.png'); png.unlink(missing_ok=True)
    rc, o, err = ctl(NEW, cat.parent / 'ready.json', 'screenshot', '--png', png, '--open-run', run, '--catalog', cat, '--capture-settings', cat.parent / 'capture.json', '--size', '1680x1050', '--theme', 'graphite', '--route', 'develop', '--overlay', 'develop-key-area', timeout=280)
    say('shot', name, 'exit', rc, (o + err)[-300:] if rc else '')
with held('guard', 10.0):
    with Desk('new', NEW, B / 'runs', B / 'exports') as d:
        d.open('dragonfly')
        for r in ('region-copy-1', 'region-2'): d.call({'operation': 'set_key_area', 'region_id': r, 'choice': 'keep'})
        time.sleep(3)
    b = F.read_bytes(); say('the file', json.loads(b)); say('the edits name an outline or a choice:', 'outline' in E.read_text() or 'choice' in E.read_text())
    with Desk('c26', TODAY, B / 'runs', B / 'exports') as d:
        s = d.open('dragonfly'); say('candidate 26 opened, error', s.get('error')); exposure(d, .25)
    say('candidate 26 saved', json.loads(E.read_text())['global']['exposure'], 'and left the file alone:', F.read_bytes() == b)
    with Desk('new', NEW, B / 'runs', B / 'exports') as d: s = d.open('dragonfly'); say('new build: areas', shown(s), 'exposure', s['development']['global']['exposure'])
    say('opening left the file alone:', F.read_bytes() == b)
    with Desk('c26', TODAY, B / 'runs', B / 'exports') as d:
        d.open('dragonfly'); old = d.snap()[1]['development']['regions'][0]
        regions(d, lambda r: r[1:]); regions(d, lambda r: r + [dict(old, name='Skin 2 copy', shape=dict(kind='ellipse', center=[.1, .1], radius=[.05, .05]))])
    say('the name was given again', [(r['id'], r['name'], r['shape']['kind']) for r in json.loads(E.read_text())['regions']], 'file left alone:', F.read_bytes() == b)
    shot('name-again')
    with Desk('new', NEW, B / 'runs', B / 'exports') as d: s = d.open('dragonfly'); say('new build: areas', shown(s)); exposure(d, .3)
    say('after the next save the file holds', [(a['region'], a['choice']) for a in json.loads(F.read_text())['areas']])
