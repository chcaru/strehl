"""Step 1: import the 141-frame folder into a scratch library as the owner would, stack it once, read the Checks,
compare the master with the kept one, and open the photograph (which seeds this stack's own ground key).
python s1-stack.py [workers]"""
import json, pathlib, sys, time
sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import desk
from desk import W, note
cap = W / 'capture'
d = desk.Desk('s1')
with desk.Lock('stack'):
    before = [(p.name, p.stat().st_size, p.stat().st_mtime_ns) for p in sorted((cap / 'glitter-weevil-close-up').iterdir())]
    d.launch('--grant', str(cap))
    try:
        _, s = d.snap()
        json.dump(s, open(W / 'work' / 's1-first.json', 'w'), indent=1)
        rc, r = d.call({'operation': 'create_project', 'name': 'Close-ups'})
        proj = r['data']['result']['id'] if 'result' in r['data'] else r['data']['id']
        rc, r = d.call({'operation': 'create_subject', 'name': 'Glitter weevil close-up', 'parent_id': proj})
        subj = r['data']['result']['id'] if 'result' in r['data'] else r['data']['id']
        rc, r = d.call({'operation': 'import_stack', 'grant_id': 'folder-1', 'relative_path': 'glitter-weevil-close-up',
                        'name': 'glitter-weevil-close-up', 'parent_id': subj})
        if rc:
            raise SystemExit('import refused')
        time.sleep(3)
        s = d.wait(lambda s: s.get('source_count') == 141 and not (s.get('busy') or {}).get('import')
                   and not (s.get('busy') or {}).get('scan'), 'import', 300)
        if len(sys.argv) > 1:
            d.call({'operation': 'set_settings', 'patch': {'workers': int(sys.argv[1])}})
        _, s = d.snap()
        json.dump(s, open(W / 'work' / 's1-imported.json', 'w'), indent=1)
        note('settings %s workers %s' % (json.dumps(s.get('settings')), s.get('workers')))
        rc, r = d.call({'operation': 'start_stack'})
        if rc:
            raise SystemExit('stack refused')
        time.sleep(4)
        d.wait(lambda s: not s['activities']['current'] and not (s.get('busy') or {}).get('stack'), 'stack', 900)
        s = d.wait(lambda s: s.get('photo_ready'), 'photograph open', 300)
        time.sleep(5)
        _, s = d.snap()
        json.dump(s, open(W / 'work' / 's1-stacked.json', 'w'), indent=1)
        note('status %s error %s photo %s' % (s.get('status'), s.get('error'), json.dumps(s.get('photo'))[:400]))
        for c in (s.get('diagnostics') or {}).get('checks') or []:
            note('check: %s' % json.dumps(c, ensure_ascii=False))
        note('development %s' % json.dumps(desk.slim(s.get('development'))))
    finally:
        d.shutdown()
    after = [(p.name, p.stat().st_size, p.stat().st_mtime_ns) for p in sorted((cap / 'glitter-weevil-close-up').iterdir())]
    note('input unchanged %s' % (before == after))
for m in sorted((W / 'library').rglob('master.tiff')):
    note('master %s %s' % (m, desk.sha(m)))
