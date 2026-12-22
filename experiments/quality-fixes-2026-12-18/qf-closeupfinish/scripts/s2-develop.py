"""Step 2: develop in the scratch desktop. The published weevil's global settings and Adaptive's settings are put in
the recipe with this stack's own seeded ground key, then the desktop measures Adaptive afresh on this photograph
(adaptive_develop, amount 1, as the owner's preset does), once for each exposure asked for. Each recipe is saved to
work\\recipe-<ev>.json and developed by the package's command line (HDR, speed 8, for measuring only).
python s2-develop.py <ev> [<ev> ...]"""
import json, pathlib, subprocess, sys, time
sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import desk
from desk import W, note
run = sorted((W / 'library').glob('*/master.tiff'))[-1].parent
own = json.load(open(W / 'owner' / 'weevil-edits.json', encoding='utf-8'))
d = desk.Desk('s2-%d' % int(time.time()))
with desk.Lock('develop', 12.0):
    d.launch('--open-run', str(run))
    try:
        d.wait(lambda s: s.get('photo_ready') and s.get('development'), 'open', 200)
        _, s = d.snap()
        base = s['development']
        note('opened %s; backdrop %s seeded %s' % (s.get('photo'), base.get('backdrop'), base.get('ground_key_seeded')))
        for ev in sys.argv[1:]:
            r = dict(base)
            r['global'] = dict(own['global'], exposure=float(ev))
            r['spatial'] = own['spatial']
            rc, _ = d.call({'operation': 'set_develop', 'recipe': r}, quiet=True)
            assert rc == 0
            rc, _ = d.call({'operation': 'adaptive_develop', 'strength': 1.0})
            assert rc == 0
            for _ in range(200):
                time.sleep(1)
                _, s = d.snap()
                f = s['development'].get('spatial') or []
                if f and f[0]['tone_ev'] != own['spatial'][0]['tone_ev']:
                    break
            else:
                raise SystemExit('Adaptive did not come back')
            json.dump(s['development'], open(W / 'work' / ('recipe-%s.json' % ev), 'w'), indent=1)
            note('ev %s: Adaptive measured: %s' % (ev, json.dumps(desk.slim(s['development']))))
            p = {k: v for k, v in s['development']['spatial'][0]['parameters'].items()}
            note('ev %s adaptive settings equal the published ones: %s' % (ev, all(abs(p[k] - v) < 1e-6 for k, v in own['spatial'][0]['parameters'].items())))
    finally:
        d.shutdown()
    for ev in sys.argv[1:]:
        out = W / 'runs' / ('ev-%s.avif' % ev)
        out.unlink(missing_ok=True)
        c = subprocess.run([str(desk.CLI), 'develop', str(run / 'master.tiff'), '--recipe', str(W / 'work' / ('recipe-%s.json' % ev)),
                            '--hdr', '--color-space', 'rec2020', '--quality', '100', '--speed', '8', '--out', str(out)],
                           env=desk.env(), capture_output=True, text=True)
        note('develop ev %s exit %d %s' % (ev, c.returncode, (c.stdout + c.stderr)[-300:].strip().replace('\n', ' | ')))
