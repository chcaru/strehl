"""The desktop's whole path on a scratch copy of the dragonfly: choice, undo, redo, file, a later session, export against the command
line byte for byte, and the round trip with candidate 24.   python session.py"""
from common import *
B = G / 'session'; shutil.rmtree(B, ignore_errors=True)
run = copy_run(B / 'runs', 'dragonfly'); F = run / 'result.strehl-key-areas.json'; E = run / 'result.strehl-edits.json'
(run / 'result.strehl-relief.json').write_text(json.dumps(dict(format=1, relief=1.0)))      # Relief on: the second field is in every comparison
state = lambda: json.loads(F.read_text())['areas'] if F.exists() else None
R = json.load(open(S / 'rec/new/dfly-keep.strehl-edits.json'))['regions'] + json.load(open(S / 'rec/new/dfly-black.strehl-edits.json'))['regions'][1:]
R[-1]['id'] = 'region-9'
def settled(d, want, label): 
    t = time.time()
    while time.time() - t < 30:
        if state() == want: say('  file:', want); return
        time.sleep(.5)
    raise SystemExit('%s: file %s, wanted %s' % (label, state(), want))
def cli(exe, out, *a):
    r = subprocess.run([str(exe), 'develop', str(run / 'master.tiff'), '--recipe', str(E), '--out', str(out), *map(str, a)], env=ENV, capture_output=True, text=True, creationflags=0x4000)
    if r.returncode: raise SystemExit(r.stderr[-800:])
def exported(d, name):
    d.call({'operation': 'export_ticked_presets'}); time.sleep(4)
    s = d.wait(lambda s: not s['export_capabilities']['station'].get('running'), 700, 'export')
    say('export', s['export_capabilities']['station'].get('result'), s['export_capabilities']['station'].get('error'))
    return sorted(pathlib.Path(d.exports).iterdir(), key=lambda p: p.stat().st_mtime)
def date(p):
    m = re.search(rb'(\d{4}):(\d\d):(\d\d) (\d\d):(\d\d):(\d\d)', p.read_bytes()[:1 << 20]); return '%s-%s-%sT%s:%s:%s' % tuple(x.decode() for x in m.groups())
with held('session', 10.0):
    keep, black = [{'region': 'region-1', 'choice': 'keep'}], None
    with Desk('new', NEW, B / 'runs', B / 'exports', ('Web', 'Print')) as d:
        s = d.open('dragonfly'); say('opened: key_areas', s['key_areas'], 'relief', s['development'].get('relief'), s.get('relief'))
        dev = s['development']; dev['regions'] = R; d.call({'operation': 'set_develop', 'recipe': dev})
        settled(d, None, 'regions alone write no areas file')
        d.call({'operation': 'set_key_area', 'region_id': 'region-1', 'choice': 'keep'}); settled(d, keep, 'keep')
        d.call({'operation': 'undo'}); settled(d, None, 'undo')
        d.call({'operation': 'redo'}); settled(d, keep, 'redo')
        d.call({'operation': 'set_key_area', 'region_id': 'region-2', 'choice': 'keep'})
        d.call({'operation': 'set_key_area', 'region_id': 'region-9', 'choice': 'black'})
        full = keep + [{'region': 'region-2', 'choice': 'keep'}, {'region': 'region-9', 'choice': 'black'}]; settled(d, full, 'three')
        d.call({'operation': 'set_key_area', 'region_id': 'gone', 'choice': 'black'}, ok=False)
        d.call({'operation': 'set_adjustments', 'adjustments': dict(dev['global'], exposure=1.1)}); time.sleep(3)
        say('snapshot', d.snap()[1]['key_areas'])
    say('Relief file after the session', (run / 'result.strehl-relief.json').read_text() if (run / 'result.strehl-relief.json').exists() else None)
    say('the edits file names an area:', 'choice' in E.read_text())
    with Desk('new', NEW, B / 'runs', B / 'exports', ('Web', 'Print')) as d:
        s = d.open('dragonfly'); assert s['key_areas']['areas'] == full and s['key_areas']['act']; say('a later session reads them')
        files = exported(d, 'new')
    presets = d.dir / 'cat' / 'export-presets.json'
    for f in files:
        name = 'Web' if f.suffix == '.avif' else 'Print'; out = B / ('cli-' + name + f.suffix)
        a = ['--side-files', '--export-presets', presets, '--preset', name]
        if name == 'Web': a += ['--artist', WORDS['artist'], '--copyright', WORDS['copyright']]
        raw = f.read_bytes(); q = None
        try: a += ['--date-time', date(f)]
        except AttributeError: pass
        off = -time.altzone if time.localtime().tm_isdst else -time.timezone
        cli(S / 'new-cli.exe', out, *a, *(['--utc-offset-minutes', off // 60] if '--date-time' in a else []))
        say('desktop equals command line', name, f.stat().st_size, sha(f) == sha(out), sha(f)[:16])
    # candidate 24 on the same folder
    b4 = sha(F)
    with Desk('c24', OLD, B / 'runs', B / 'exports24', ('Print',)) as d:
        s = d.open('dragonfly'); say('candidate 24 opened; warnings', s.get('warnings'), 'key_areas' in s)
        d.call({'operation': 'set_adjustments', 'adjustments': dict(s['development']['global'], exposure=1.05)}); time.sleep(3)
        old = exported(d, 'c24')[-1]
    say('candidate 24 left the areas file as it was:', sha(F) == b4, 'and saved exposure', json.loads(E.read_text())['global']['exposure'])
    cli(S / 'new-cli.exe', B / 'none.tif', '--without-side-files', '--export-presets', presets, '--preset', 'Print', '--date-time', date(old), '--utc-offset-minutes', off // 60)
    say("candidate 24's picture is the one without the areas:", sha(old) == sha(B / 'none.tif'))
    with Desk('new', NEW, B / 'runs', B / 'exports', ()) as d:
        s = d.open('dragonfly'); say('back in the new build:', s['key_areas']['areas'] == full, s['development']['global']['exposure'], s.get('warnings'))
