"""Render a capture with the installed engine into scratch, with a private cache.

  python render.py <capture folder> <out folder> <label> [NAME=VALUE ...]

Runs `strehl-cli stack <folder> --merge pyramid --srgb --out <out>/<label>.tiff
--linear-master <out>/<label>-master.tiff` with STREHL_PIXEL_SHIFT=remosaic and
STREHL_GPU_FOLD=auto (what the desktop sets), STREHL_CACHE_DIR pointing at
<out>/cache (the owner's shared cache is not read or written), every other STREHL_*
variable removed, then the NAME=VALUE pairs applied. The process runs at below-normal
priority. The engine's output goes to <out>/<label>.log; the wall time is printed.
"""
import os
import pathlib
import subprocess
import sys
import time

CLI = os.path.join(os.environ['LOCALAPPDATA'], 'Programs', 'Strehl', 'strehl-cli.exe')
folder, out, label = sys.argv[1], pathlib.Path(sys.argv[2]), sys.argv[3]
out.mkdir(parents=True, exist_ok=True)
env = {k: v for k, v in os.environ.items() if not k.startswith('STREHL_')}
env.update({'STREHL_PIXEL_SHIFT': 'remosaic', 'STREHL_GPU_FOLD': 'auto', 'STREHL_CACHE_DIR': str(out / 'cache')})
extra = []
for pair in sys.argv[4:]:
    if pair.startswith('--'):
        extra.append(pair)
        continue
    k, v = pair.split('=', 1)
    env[k] = v
cmd = [CLI, 'stack', folder, '--merge', 'pyramid', '--srgb', '--out', str(out / (label + '.tiff')),
       '--linear-master', str(out / (label + '-master.tiff'))] + extra
t0 = time.time()
with open(out / (label + '.log'), 'wb') as log:
    log.write((' '.join(cmd) + '\n' + ' '.join('%s=%s' % (k, v) for k, v in sorted(env.items()) if k.startswith('STREHL_')) + '\n').encode())
    log.flush()
    p = subprocess.run(cmd, env=env, stdout=log, stderr=subprocess.STDOUT,
                       creationflags=getattr(subprocess, 'BELOW_NORMAL_PRIORITY_CLASS', 0))
print(label, 'exit', p.returncode, '%.1f s' % (time.time() - t0), flush=True)
