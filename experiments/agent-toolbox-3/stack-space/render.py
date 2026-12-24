"""One whole-stack render by the product's own program with a given warp map, the settings of the published re-stacks. Run by locked.py.

    python -B render.py SUBJECT MAP TAG     -> G:/strehl-work/tb3-stack-space/render/TAG/master.tiff
"""
import os
import pathlib
import shutil
import subprocess
import sys

import columns as C

EXE = 'C:/strehl-scratch/impl/qf-c24/package/c24/strehl-cli.exe'
subject, wm, tag = sys.argv[1:4]
out = C.ROOT / 'render' / tag
out.mkdir(parents=True, exist_ok=True)
own = out / 'map.txt'
shutil.copyfile(wm, own)
for d in ('cache', 'local', 'state'):
    (out / d).mkdir(exist_ok=True)
env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
env.update(STREHL_UI_PROGRESS='1', STREHL_GPU_FOLD='auto', STREHL_TEMPORAL_ENERGY='off', STREHL_DEPTH_MAP='on',
           STREHL_HIGHLIGHT_REPORT=str(out / 'highlight-report.jsonl'), STREHL_ALIGN_TILES='infocus', STREHL_HIGHLIGHT_SHIFT='fallback',
           STREHL_TONE_GROUND='key', STREHL_GROUND_REGION='robust', STREHL_CACHE_DIR=str(out / 'cache'), LOCALAPPDATA=str(out / 'local'),
           STREHL_PIXEL_SHIFT='remosaic', STREHL_PIXEL_SHIFT_ASSEMBLY='refused', STREHL_RESTORE_GLINTS='carry', STREHL_DECODE_THREADS='4',
           STREHL_READ_AHEAD_MB='2048', STREHL_PYRAMID_WORKERS='2', STREHL_WARPMAP=str(own))
rc = subprocess.run([EXE, 'stack', str(pathlib.Path(C.S[subject]['cap'])), '--merge', 'pyramid', '--srgb', '--out', str(out / 'result.tiff'),
                     '--linear-master', str(out / 'master.tiff')], env=env, stdin=subprocess.DEVNULL).returncode
(out / 'result.tiff').unlink(missing_ok=True)
shutil.rmtree(out / 'cache', ignore_errors=True)
print('exit', rc)
sys.exit(rc)
