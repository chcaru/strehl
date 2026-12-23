"""Question 7 and 1: a second photograph opened after a plate; what candidate 24 leaves of studio.json; a version saved with a plate and restored in both builds."""
from rv import *  # noqa: F403

copies = W / 'runs-q7'
shutil.rmtree(copies, ignore_errors=True)
a, b = copy_run(P, copies), copy_run(GOLD, copies)
fa, fb = (r / 'result.strehl-plate.json' for r in (a, b))
bytes_b = (b / 'result.strehl-edits.json').read_bytes()
out = {}
frame = lambda s: (s.get('plate') or {}).get('frame')
with held('q7 two photographs'):
    with Desk('q7-new', NUI, copies, W / 'exports-q7') as d:
        cat = d.catalog
        out['snapshot keys about it'] = sorted((d.open(P).get('plate') or {}))
        d.call({'operation': 'set_plate', 'frame': {'center': [4752, 3168], 'size': [6000, 9000], 'turn_deg': 72.5}})
        s = d.wait(lambda s: fa.exists(), label='plate saved')
        time.sleep(2)
        out['first photograph, plate'] = frame(d.snap()[1])
        s = d.open(GOLD)
        time.sleep(3)
        out['second photograph opened after it'] = {'frame': frame(d.snap()[1]), 'its edits file unchanged': (b / 'result.strehl-edits.json').read_bytes() == bytes_b, 'no plate file': not fb.exists()}
        rc, o = d.call({'operation': 'undo'}, ok=False)
        time.sleep(2)
        out['undo there'] = {'exit': rc, 'frame': frame(d.snap()[1]), 'first photograph\'s plate still there': fa.exists()}
        for _ in range(60):
            rc, o = d.call({'operation': 'place_plate', 'fill': 0.7, 'aspect': '4:5'}, ok=False)
            if rc == 0 or 'being read' not in o:
                break
            time.sleep(1)
        time.sleep(4)
        out['4:5 at 70 % on the second'] = frame(d.snap()[1])
        s = d.open(P)
        out['back at the first'] = frame(s)
        d.call({'operation': 'save_edit_version', 'name': 'with the plate'})
        time.sleep(4)
        d.call({'operation': 'set_plate'})
        d.wait(lambda s: not fa.exists(), label='reset')
        time.sleep(2)
        s = d.snap()[1]
        vs = s['photo_history'].get('versions') or s['photo_history'].get('entries') or []
        vid = next(v['id'] for v in vs if v.get('name') == 'with the plate')
        d.call({'operation': 'restore_edit_version', 'id': vid})
        d.wait(lambda s: fa.exists(), label='restored')
        time.sleep(2)
        out['version with a plate, restored by the new build'] = frame(d.snap()[1])
    st = cat.parent / 'studio.json'
    out['studio.json after the new build'] = json.loads(st.read_text())
    # The owner's kept choices, then candidate 24 saves its preferences.
    kept = {**json.loads(st.read_text()), 'theme': 'instrument', 'artist': 'x', 'plate': {'fill': 0.7, 'aspect': '4:5', 'suggestions': True}}
    st.write_text(json.dumps(kept))
    before = st.read_bytes()
    with Desk('q7-c24', OUI, copies, W / 'exports-q7', cat) as d:
        d.open(P)
        d.call({'operation': 'restore_edit_version', 'id': vid})
        time.sleep(4)
        _, s = d.snap()
        out['the same version, restored by candidate 24'] = {'crop': s['development'].get('crop'), 'error': s.get('error'), 'plate file still there': fa.exists()}
    out['studio.json: candidate 24 kept it as it was'] = st.read_bytes() == before
    out['studio.json after candidate 24'] = json.loads(st.read_text())
    with Desk('q7-new2', NUI, copies, W / 'exports-q7', cat) as d:
        s = d.open(P)
        out['new build again'] = {'frame': frame(s), 'plate block': s.get('plate')}
keep('two photographs', out)
