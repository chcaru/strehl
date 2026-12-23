"""Rule 56, both ways, on one photograph the author did not use. New build and candidate 24 take turns on ONE scratch catalogue."""
from rv import *  # noqa: F403

copies = W / 'runs-56'
shutil.rmtree(copies, ignore_errors=True)
run = copy_run(P, copies)
E, F = run / 'result.strehl-edits.json', run / 'result.strehl-plate.json'
C1 = edits(W / 'states' / 'tilt-plus')['crop']
C2 = edits(W / 'states' / 'edge')['crop']
out, cat = {}, None


def step(name, s=None, **more):
    e = edits(run)
    out[name] = {'edits crop': e.get('crop'), 'exposure': e['global'].get('exposure'), 'plate file': json.loads(F.read_text())['plate'] if F.exists() else None,
                 **({'shown': (s.get('plate') or {}).get('frame') if 'plate' in s else s['development'].get('crop'), 'error': s.get('error'),
                     'notices': [n.get('text', n) if isinstance(n, dict) else n for n in s.get('notices') or []]} if s else {}), **more}
    say(name, json.dumps(out[name])[:900])


def settle(d, want=lambda: True):
    s = d.wait(lambda s: s.get('photo_ready') and want(), label='saved')
    time.sleep(2.5)
    return d.snap()[1]


def adjust(d, s, **k):
    d.call({'operation': 'set_adjustments', 'adjustments': {**s['development']['global'], **k}})
    key, v = next(iter(k.items()))
    return settle(d, lambda: abs((edits(run)['global'].get(key) or 0) - v) < 1e-5)


with held('rule 56'):
    with Desk('56-1-c24', OUI, copies, W / 'exports-56') as d:
        cat = d.catalog
        s = d.open(P)
        d.call({'operation': 'set_develop', 'recipe': {**s['development'], 'crop': C1}})
        step('1 candidate 24 crops', settle(d, lambda: edits(run).get('crop') is not None))
    with Desk('56-2-new', NUI, copies, W / 'exports-56', cat) as d:
        s = d.open(P)
        step('2a new opens it', s)
        d.call({'operation': 'save_edit_version', 'name': 'before the plate'})
        time.sleep(3)
        s = d.snap()[1]
        f = s['plate']['frame']
        d.call({'operation': 'set_plate', 'frame': {'center': f['center'], 'size': [f['size'][1], f['size'][0] + 1800], 'turn_deg': f['turn_deg'] + 90}})
        s = settle(d, F.exists)
        step('2b new makes a plate of it', s)
        d.call({'operation': 'undo'})
        step('2c undo', settle(d, lambda: not F.exists()))
        d.call({'operation': 'redo'})
        step('2d redo', settle(d, F.exists))
        for _ in range(60):
            rc, o = d.call({'operation': 'place_plate', 'fill': 0.7, 'aspect': '4:5'}, ok=False)
            if rc == 0 or 'being read' not in o:
                break
            time.sleep(1)
        d.call({'operation': 'undo'})
        settle(d)
        hist = d.snap()[1].get('photo_history')
        out['versions'] = hist
    out['studio after new'] = json.loads((cat.parent / 'studio.json').read_text())
    with Desk('56-3-c24', OUI, copies, W / 'exports-56', cat) as d:
        s = d.open(P)
        step('3a candidate 24 opens the plate', s)
        s = adjust(d, s, exposure=0.5)
        step('3b and changes the exposure', s)
        d.call({'operation': 'set_develop', 'recipe': {**s['development'], 'crop': C2}})
        step('3c and crops again', settle(d, lambda: edits(run).get('crop') is not None))
    out['studio after candidate 24'] = json.loads((cat.parent / 'studio.json').read_text())
    with Desk('56-4-new', NUI, copies, W / 'exports-56', cat) as d:
        s = d.open(P)
        step('4a new opens plate and crop', s)
        s = adjust(d, s, exposure=0.6)
        step('4b an edit keeps both', s)
        d.call({'operation': 'set_plate'})
        step('4c Reset brings the crop back', settle(d, lambda: not F.exists()))
        d.call({'operation': 'undo'})
        s = settle(d, F.exists)
        step('4d undo', s)
        f = s['plate']['frame']
        d.call({'operation': 'set_plate', 'frame': {'center': [f['center'][0] + 40, f['center'][1]], 'size': f['size'], 'turn_deg': f['turn_deg']}})
        step('4e moving the plate', settle(d))
        time.sleep(2)
        step('4f moving the plate, saved')
    with Desk('56-5-c24', OUI, copies, W / 'exports-56', cat) as d:
        s = d.open(P)
        step('5a candidate 24 opens', s)
        try:
            v = next(v for v in (s['photo_history'].get('versions') or s['photo_history'].get('entries') or []) if v.get('name') == 'before the plate')
            d.call({'operation': 'restore_edit_version', 'id': v['id']})
            step('5b restores the version from before the plate', settle(d, lambda: edits(run).get('crop') is not None))
        except Exception as e:      # noqa: BLE001
            step('5b no version restored', None, why=repr(e))
    with Desk('56-6-new', NUI, copies, W / 'exports-56', cat) as d:
        step('6 new opens after that', d.open(P))
keep('rule 56', out)
