"""One master through `strehl develop` on the processor, watched.   python -B dev.py <subject> <arm> [name exposure-added]"""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import json, os, pathlib, subprocess, time, psutil
P = pathlib.Path('G:/strehl-work/qf-pitcard'); W = P / 'sheets'; G = pathlib.Path('G:/strehl-work')
RECIPE = {'dragonfly': G / 'tb4-trial-dragonfly/owner-recipe.json', 'beetle': G / 'agent-develop-sternocera/rec-b1.json', 'scarab': G / 'agent-develop-scarab/out/bar-careful3.json'}
s, arm = sys.argv[1:3]; name, more = (sys.argv[3], float(sys.argv[4])) if len(sys.argv) > 3 else ('', 0.)
r = json.loads(RECIPE[s].read_text('utf-8')); r['global']['exposure'] += more
rec = W / f'{s}{name}.json'; rec.write_text(json.dumps(r)); out = W / f'{s}-{arm}{name}.tiff'
own = str(W / 'own'); env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
env.update(LOCALAPPDATA=own, APPDATA=own, TEMP=own, TMP=own, STREHL_CACHE_DIR=own + '/cache', RAYON_NUM_THREADS='8'); os.makedirs(own, exist_ok=True)
q = subprocess.Popen([str(P / 'bin/strehl-last.exe'), 'develop', str(P / f'whole/{s}-{arm}/master.tiff'), '--recipe', str(rec), '--without-side-files', *([] if r.get('backdrop') else ['--seed-ground-key']), '--out', str(out)],
                     env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, creationflags=0x4000); h, peak = psutil.Process(q.pid), 0
while q.poll() is None:
    try: peak = max(peak, h.memory_info().private)
    except psutil.Error: pass
    if peak > 4 * 2 ** 30 or psutil.virtual_memory().available < 10 * 2 ** 30: q.kill(); print('stopped')
    time.sleep(.1)
said = q.stdout.read(); print(s, arm, name, 'exit', q.returncode, 'peak %.2f GB' % (peak / 2 ** 30), 'backdrop' if r.get('backdrop') else 'seeded key', [t for t in said.splitlines() if t.startswith('ground key')], said[-300:] if q.returncode else '')
