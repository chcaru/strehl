"""What the person sees where a line is damaged: a picture of the window, then the button's own word pressed through the model."""
from kit import *
OUT = R / 'tmp' / f'shot-{time.time_ns()}'; OUT.mkdir(); st = OUT / 'st'; st.mkdir()
run = made(OUT / 'p'); h = run / 'result.strehl-history.jsonl'; e = run / 'result.strehl-edits.json'
for i in range(4): step(HEAD, e, st, lambda s: s['global'].update(tint=float(i)), True, name=f's{i}')
model(HEAD, e, st, 'hold', True, name='the left eye', place={'shape': {'kind': 'ellipse', 'center': [.5, .5], 'radius': [.1, .1]}})
L = h.read_bytes().split(b'\n'); L[4] = L[4][:len(L[4]) // 2]; h.write_bytes(b'\n'.join(L))
with Desk(HEAD, run, st, True) as d:
    say('history', {k: v for k, v in d.snap()['history'].items() if v and k != 'steps'})
    say('the slider', d.do('set_adjustments', adjustments={'exposure': .4}).get('error') or 'ok'); time.sleep(3); say('settings file', json.loads(e.read_text('utf-8'))['global'].get('exposure')); say('history file untouched', h.read_bytes() == b'\n'.join(L))
png = R / 'probes/kept/damaged-window.png'; png.unlink(missing_ok=True)
r = subprocess.run([sys.executable, '-I', str(CTL), '--exe', str(HEAD / 'strehl-ui.exe'), 'screenshot', '--open-run', str(run), '--route', 'develop', '--png', str(png), '--catalog', str(st / 'projects.json'), '--capture-settings', str(st / 'capture.json')], capture_output=True, text=True, env=env(st, True), encoding='utf-8'); say('shot', (r.stdout + r.stderr)[-300:])
