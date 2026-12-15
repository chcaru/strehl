"""Lane site-sdr: run one copy of the site's photo build into scratch, never into the site's folders.

A fake repository root per arm holds the script, its excluded-photos list and a copy of the committed
manifest, so the build's manifest write lands in scratch. The staging tree is a scratch folder. Every
R2 and Cloudflare variable is removed from the build's environment (build_photos.py reads none and
uploads nothing; it has no network code). The build runs at below-normal priority.

  python run_build.py <arm> <staging> <log> [--localappdata DIR] [--ffmpeg EXE] [-- build args...]

<arm> is a folder holding tools/photos/build_photos.py. The build's own exit code is written as the
log's last line and returned.
"""
import os
import pathlib
import subprocess
import sys

BELOW_NORMAL = 0x00004000

args = sys.argv[1:]
extra = []
if '--' in args:
    at = args.index('--')
    args, extra = args[:at], args[at + 1:]
arm, staging, log = pathlib.Path(args[0]), pathlib.Path(args[1]), pathlib.Path(args[2])
env = {k: v for k, v in os.environ.items()
       if not k.upper().startswith(('R2_', 'CLOUDFLARE_', 'AWS_'))}
env['PHOTOS_STAGING_DIR'] = str(staging)
if '--localappdata' in args:
    env['LOCALAPPDATA'] = args[args.index('--localappdata') + 1]
if '--ffmpeg' in args:
    env['FFMPEG_BIN'] = args[args.index('--ffmpeg') + 1]
script = arm / 'tools' / 'photos' / 'build_photos.py'
with open(log, 'w', encoding='utf-8') as out:
    out.write(f'{script} {" ".join(extra)}\nPHOTOS_STAGING_DIR={staging}\nLOCALAPPDATA={env.get("LOCALAPPDATA")}\n'
              f'FFMPEG_BIN={env.get("FFMPEG_BIN")}\n')
    out.flush()
    r = subprocess.run([sys.executable, '-X', 'faulthandler', str(script), *extra], stdout=out,
                       stderr=subprocess.STDOUT, env=env, creationflags=BELOW_NORMAL)
    out.write(f'\nexit {r.returncode}\n')
print(arm.name, 'exit', r.returncode)
sys.exit(r.returncode)
