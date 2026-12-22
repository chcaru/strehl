"""Step 3: put the chosen recipe in the scratch desktop with Adaptive measured on this stack at that exposure, clear the particle dots with the Heal tool's Clear to ground,
export the ticked presets (Web and HDR, the owner's as they stand), and take the desktop's own preview to compare.
python s3-export.py <exposure, stops> <spots json: [[x, y], ...]>"""
import base64, json, pathlib, sys, time
sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import desk
from desk import W, note
run = sorted((W / 'library').glob('*/master.tiff'))[-1].parent
ev = float(sys.argv[1]); spots = json.load(open(sys.argv[2]))
own = json.load(open(W / 'owner' / 'weevil-edits.json', encoding='utf-8'))
d = desk.Desk('s3-%d' % int(time.time()))
with desk.Lock('export', 12.0):
    d.launch('--open-run', str(run))
    try:
        d.wait(lambda s: s.get('photo_ready') and s.get('development'), 'open', 200)
        _, s = d.snap()
        recipe = dict(s['development'], spatial=own['spatial'])
        recipe['global'] = dict(own['global'], exposure=ev)
        rc, _ = d.call({'operation': 'set_develop', 'recipe': recipe}, quiet=True)
        assert rc == 0
        rc, _ = d.call({'operation': 'adaptive_develop', 'strength': 1.0})
        assert rc == 0
        for _ in range(200):
            time.sleep(1)
            _, s = d.snap()
            if s['development']['spatial'][0]['tone_ev'] != own['spatial'][0]['tone_ev']:
                break
        else:
            raise SystemExit('Adaptive did not come back')
        recipe = s['development']
        json.dump(recipe, open(W / 'work' / 'recipe-final.json', 'w', newline='\n'), indent=1)
        note('final recipe %s' % json.dumps(desk.slim(recipe)))
        rc, r = d.call({'operation': 'preview', 'target': {'kind': 'final'}, 'max_side': 1024}, quiet=True)
        def keep(r, name):
            i = r['data'].get('image') or r['data'].get('result', {}).get('image') or r.get('image')
            (W / 'work' / name).write_bytes(base64.b64decode(i['data'])); note('%s %s' % (name, i['mime_type']))
        try:
            keep(r, 'preview.png')
        except Exception as e:
            note('preview: %s %s' % (e, json.dumps(desk.slim(r))[:400]))
        for x, y in spots:
            d.call({'operation': 'clear_ground_spot', 'at': [(x + .5) / 9504, (y + .5) / 6336], 'reach_px': 10})
        _, s = d.snap()
        json.dump(s, open(W / 'work' / 's3-developed.json', 'w'), indent=1)
        a, b = dict(s['development']), dict(recipe)
        note('recipe fields that differ from the one sent: %s' % sorted(k for k in set(a) | set(b) if json.dumps(desk.slim(a.get(k), 10**9)) != json.dumps(desk.slim(b.get(k), 10**9))))
        st = s['export_capabilities']['station']
        note('ticked %s; destination %s' % (json.dumps(st['ticked']), s['export_capabilities'].get('destination')))
        rc, _ = d.call({'operation': 'export_ticked_presets'})
        assert rc == 0
        time.sleep(4)
        s = d.wait(lambda s: not s['export_capabilities']['station']['running'], 'export', 840)
        note('export result %s error %s' % (s['export_capabilities']['station'].get('result'), s['export_capabilities']['station'].get('error')))
    finally:
        d.shutdown()
    import tierrun
    tierrun.run()
for p in sorted(W.rglob('*.avif')):
    note('%s %d bytes %s' % (p, p.stat().st_size, desk.sha(p)[:16]))
