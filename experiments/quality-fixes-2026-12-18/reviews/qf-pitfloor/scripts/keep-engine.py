"""Folds of the two kept windows (another lane's, read only) by the ENGINE's own code.    under under.py: python -B under.py cmd keep-engine 27 python -B <this>
Arms: off; the haze rule; per-level clamp; both, which the engine is expected to refuse. Output: keep/<window>-<arm>/ (light-*.f32, chosen-*.f32)."""
import os
import pathlib
import shutil
import subprocess
import sys
P = 'G:/strehl-work/tb3-window/bin/strehl-r2.exe'
K = 'G:/strehl-work/tb3-window/store2/'
O = pathlib.Path('G:/strehl-work/qf-review-pitfloor/keep')
ENV = {k: v for k, v in os.environ.items() if not k.upper().startswith('STREHL_')} | {'LOCALAPPDATA': str(O / 'settings'), 'STREHL_CACHE_DIR': str(O / 'cache')}
RC, PL = 'STREHL_PYRAMID_COARSE_EVIDENCE=relative-contrast', 'STREHL_HULL=per-level'
for w in sys.argv[1:] or ('beetle', 'scarab'):
    for arm, on, sets in (('off', 'card', ()), ('haze', 'card', (RC,)), ('off-cpu', 'processor', ()), ('level', 'processor', (PL,)), ('haze-level', 'processor', (RC, PL)), ('unclamped', 'card', ('STREHL_HULL=unclamped',))):
        d = O / ('%s-%s' % (w, arm))
        shutil.rmtree(d, ignore_errors=True)
        x = subprocess.run([P, 'window', K + w, '--on', on, '--out', str(d), '--filled-by', '6aaa06c6b26f8f340b8bfd70d64f80f2dd3cc54e2ecdcb6ac721256aefe5819b', *[q for s in sets for q in ('--set', s)]], env=ENV, capture_output=True, text=True)
        print(w, arm, 'exit', x.returncode, (x.stdout + x.stderr)[-700:].replace('\n', ' / '), flush=True)
