"""Learned lane: the renders one stack needs, in order, resumable.

  python batch.py <name> <capture folder> [arms...]

Arms (default: fold-odd fold-even def-odd def-even):
  fold-odd / fold-even   STREHL_FRAME_PARITY=odd|even, STREHL_OPTICAL_RESTORE=off  (the Noise2Noise pair)
  def-odd / def-even     STREHL_FRAME_PARITY=odd|even, default settings (each half restored from its own frames)
  fold / def             every plane, fold only / default (for the look and the full-stack application)
  p<k>                   plane k alone (STREHL_FRAME_PARITY=k-k), fold only, lateral colour reused from <name>-def
Outputs C:/strehl-scratch/frontier/learned/out/<name>-<arm>/master.tiff (float linear BT.709) through
learned/render.py (desktop settings, render.lock held per render). An arm whose sha256.txt says exit 0 and
whose master exists is skipped. The result.tiff of each render is deleted (not used).
"""
import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
OUT = pathlib.Path('C:/strehl-scratch/frontier/learned/out')
ARMS = {
    'fold-odd': ['STREHL_FRAME_PARITY=odd', 'STREHL_OPTICAL_RESTORE=off'],
    'fold-even': ['STREHL_FRAME_PARITY=even', 'STREHL_OPTICAL_RESTORE=off'],
    'def-odd': ['STREHL_FRAME_PARITY=odd'],
    'def-even': ['STREHL_FRAME_PARITY=even'],
    'fold': ['STREHL_OPTICAL_RESTORE=off'],
    'def': [],
}

name, capture = sys.argv[1], sys.argv[2]
arms = sys.argv[3:] or ['fold-odd', 'fold-even', 'def-odd', 'def-even']
for arm in arms:
    tag = '%s-%s' % (name, arm)
    if arm[0] == 'p' and arm[1:].isdigit():
        # one plane alone, fold only; lateral colour reused from the stack's own default render
        k = int(arm[1:])
        ARMS[arm] = ['STREHL_FRAME_PARITY=%d-%d' % (k, k), 'STREHL_OPTICAL_RESTORE=off',
                     'STREHL_REUSE_CA_FROM=' + str(OUT / (name + '-def') / 'log.txt')]
    d = OUT / tag
    done = d / 'sha256.txt'
    if done.exists() and 'exit 0' in done.read_text() and (d / 'master.tiff').exists():
        print(tag, 'exists', flush=True)
        continue
    p = subprocess.run([sys.executable, str(HERE / 'render.py'), tag, capture, '--master'] + ARMS[arm],
                       capture_output=True, text=True)
    print((p.stdout.strip().splitlines() or ['?'])[-1], p.stderr.strip()[-300:], flush=True)
    (d / 'result.tiff').unlink(missing_ok=True)
