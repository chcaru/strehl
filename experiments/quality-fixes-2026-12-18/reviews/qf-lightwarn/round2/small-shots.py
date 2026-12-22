"""Review, delta: the standing rows in a small window, offscreen, from the desktop's own fixtures (dead-end controller 127.0.0.1:9).
python -I small-shots.py <strehl-ui.exe> <work> <png dir>"""
import importlib.util, json, os, pathlib, subprocess, sys
HERE = pathlib.Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('R', HERE / 'run-rv.py'); R = importlib.util.module_from_spec(spec); spec.loader.exec_module(R)
CTL = r'C:\strehl-scratch\impl\wt\qf-review-lightwarn-src2\scripts\strehl-control.py'
ui, work, png = (pathlib.Path(a).resolve() for a in sys.argv[1:4])
R.refuse_owner_area(work, png)
(work / 'local').mkdir(parents=True); png.mkdir(exist_ok=True)
env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
env['LOCALAPPDATA'] = str(work / 'local')
c = work / 'capture.json'
c.write_text(json.dumps({'controller': 'http://127.0.0.1:9', 'pairing_key': '0' * 48, 'lan': '127.0.0.0/8', 'receiver_config': str(work / 'receiver.json')}))
(work / 'receiver.runs.json').write_text('{}')
t = R.acquire('small-shots')
try:
    for fx, size in (('flight+power-light', '1180x720'), ('glance+fault', '1180x720'), ('plan+fault', '1180x720'), ('flight+power-done', '1440x900'), ('glance+fault', '1680x1050')):
        n = 'sm-%s-%s.png' % (fx.replace('+', '-'), size)
        r = subprocess.run([sys.executable, '-I', CTL, '--exe', str(ui), '--timeout', '90', 'screenshot', '--route', 'capture', '--capture-settings', str(c),
                            '--capture-fixture', fx, '--size', size, '--png', str(png / n), '--catalog', str(work / (n + '.projects.json'))], env=env, capture_output=True, text=True, timeout=180)
        print(n, r.returncode, r.stderr[-200:], flush=True)
finally:
    R.release(t)
