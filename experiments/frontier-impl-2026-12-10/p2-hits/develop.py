"""Lane p2-hits: the desktop's default export of a render's master, with the ground key on and off.

    python -I develop.py <exe> <arm> [<arm> ...]

<exe> is a release build of `strehl-edit`'s example `ground-key-review` (the census lane's tool,
`experiments/frontier-2026-12-10/census.md` section 1): DevelopmentRecipe::default() with the ground key seeded as
the desktop seeds it, 16-bit sRGB TIFF. Writes key-on.tiff, key-off.tiff and develop-log.txt beside the arm's
master. Waits while quiet.flag exists.
"""
import pathlib
import subprocess
import sys
import time

QUIET = pathlib.Path('C:/strehl-scratch/impl/locks/quiet.flag')
ROOT = pathlib.Path('C:/strehl-scratch/impl/p2-hits/render')
exe = sys.argv[1]
for arm in sys.argv[2:]:
    while QUIET.exists():
        time.sleep(60)
    out = ROOT / arm
    with open(out / 'develop-log.txt', 'w', encoding='utf-8', errors='replace') as log:
        rc = subprocess.run([exe, str(out / 'master.tiff'), str(out)], stdout=log, stderr=subprocess.STDOUT).returncode
        log.write('\nexit %d\n' % rc)
    (out / 'key-off.tiff').unlink(missing_ok=True)   # not measured; disk is short
    print(arm, 'develop exit', rc, flush=True)
