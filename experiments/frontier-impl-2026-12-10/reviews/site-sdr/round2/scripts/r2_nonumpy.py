"""Round 2 review: what the owner sees when numpy is missing. Runs the scratch arm's build_photos.py
with numpy made unimportable (sys.modules['numpy'] = None), the R2/Cloudflare/AWS variables removed,
staging and history in scratch, and the round-2 ffmpeg stand-in. Prints the exit and what was written.

  python -I r2_nonumpy.py
"""
import os
import pathlib
import subprocess
import sys

R = pathlib.Path(r'C:\strehl-scratch\impl\review-site')
script = R / 'arm-r2' / 'tools' / 'photos' / 'build_photos.py'
staging = R / 'r2' / 'staging-nonumpy'
env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('R2_', 'CLOUDFLARE_', 'AWS_'))}
env.update(PHOTOS_STAGING_DIR=str(staging), LOCALAPPDATA=str(R / 'hist-r2'),
           FFMPEG_BIN=str(R / 'r2' / 'ffshim2.cmd'))
code = ("import sys, runpy; sys.modules['numpy'] = None; sys.argv = [sys.argv[1], 'real']; "
        "runpy.run_path(sys.argv[0], run_name='__main__')")
p = subprocess.run([sys.executable, '-c', code, str(script)], capture_output=True, text=True, env=env)
print('exit', p.returncode)
print((p.stdout + p.stderr)[-1500:])
print('written:', sorted(str(x.relative_to(staging)) for x in staging.rglob('*')) if staging.exists() else 'nothing')
