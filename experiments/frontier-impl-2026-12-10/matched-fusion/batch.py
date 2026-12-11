"""The lane's renders, one after another through render.py (each takes the GPU lock through the queue).

    python -I batch.py <cli exe> <capture> <prefix> <arm>[:keep] [<arm>[:keep] ...]

Arms (KEY=VALUE sets on top of the desktop's defaults):
  off      every default (identity: the master's SHA-256 against today's)
  offcpu   STREHL_GPU_FOLD=off
  wire     STREHL_FUSION_LIFTED_EXPONENT=8, STREHL_FUSION_LIFTED_GAIN=off (CPU fold: must give off's bytes)
  pN       STREHL_FUSION_LIFTED_EXPONENT=N (restoration on, as shipped)
  pNnogain the same with STREHL_FUSION_LIFTED_GAIN=off
  h-<arm>  the arm as two half-stacks (STREHL_FRAME_PARITY=even, odd), restoration off
":keep" keeps result.tiff (for the owner's crops).
"""
import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
cli, capture, prefix = sys.argv[1], sys.argv[2], sys.argv[3]


def env_of(arm):
    if arm == 'off':
        return []
    if arm == 'offcpu':
        return ['STREHL_GPU_FOLD=off']
    if arm == 'wire':
        return ['STREHL_FUSION_LIFTED_EXPONENT=8', 'STREHL_FUSION_LIFTED_GAIN=off']
    if arm.startswith('p'):
        nogain = arm.endswith('nogain')
        p = arm[1:].replace('nogain', '')
        out = ['STREHL_FUSION_LIFTED_EXPONENT=' + p]
        if nogain:
            out.append('STREHL_FUSION_LIFTED_GAIN=off')
        return out
    raise SystemExit('unknown arm ' + arm)


failed = 0
for spec in sys.argv[4:]:
    arm, _, keep = spec.partition(':')
    runs = []
    if arm.startswith('h-'):
        base = arm[2:]
        for par in ('even', 'odd'):
            runs.append(('%s-%s-%s' % (prefix, arm, par),
                         env_of(base) + ['STREHL_FRAME_PARITY=' + par, 'STREHL_OPTICAL_RESTORE=off']))
    else:
        runs.append(('%s-%s' % (prefix, arm), env_of(arm)))
    for tag, env in runs:
        cmd = [sys.executable, '-I', str(HERE / 'render.py'), tag, cli, capture] + (['--keep-result'] if keep else []) + env
        print('render', tag, ' '.join(env), flush=True)
        rc = subprocess.run(cmd).returncode
        if rc != 0:
            failed += 1
            print('FAILED', tag, rc, flush=True)
print('batch done, failed', failed, flush=True)
sys.exit(1 if failed else 0)
