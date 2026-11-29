"""One render as scripts/second-subject.py renders an arm's full stack (same command and env).

  python render-one.py CLI STACK OUTDIR LABEL [NAME=VALUE ...]
"""
import os
import pathlib
import subprocess
import sys
import time

cli, stack, out, label = sys.argv[1:5]
extra = dict(s.split('=', 1) for s in sys.argv[5:])
out = pathlib.Path(out)
out.mkdir(parents=True, exist_ok=True)
env = {k: v for k, v in os.environ.items() if not k.startswith('STREHL_')}
env.update({'STREHL_PIXEL_SHIFT': 'remosaic', 'STREHL_CACHE_DIR': str(out / ('cache-' + label)),
            'STREHL_GPU_FOLD': 'auto'})
env.update(extra)
cmd = [cli, 'stack', stack, '--merge', 'pyramid', '--srgb', '--out', str(out / (label + '.tiff')),
       '--linear-master', str(out / (label + '-master.tiff'))]
t0 = time.time()
with open(out / (label + '.log'), 'wb') as log:
    log.write((' '.join(cmd) + '\n' + ' '.join(f'{k}={v}' for k, v in sorted(env.items())
                                               if k.startswith('STREHL_')) + '\n').encode())
    log.flush()
    p = subprocess.run(cmd, env=env, stdout=log, stderr=subprocess.STDOUT,
                       creationflags=getattr(subprocess, 'BELOW_NORMAL_PRIORITY_CLASS', 0))
print(label, 'exit', p.returncode, round(time.time() - t0, 1), 's')
sys.exit(p.returncode)
