"""Run arms in sequence: python -I arms.py PREFIX ARM... where ARM is
label:engine:gpu:stack:K=V,K=V (stack s29|s28|s26)."""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).parent
STACKS = {
    's29': r'D:\StrehlCaptures\stack-1795947971615-23060',
    's28': r'D:\StrehlCaptures\stack-1795860804269-14989',
    's26': r'D:\StrehlCaptures\stack-1795713444768-14989',
}
prefix = sys.argv[1]
for spec in sys.argv[2:]:
    label, engine, gpu, stack, envs = (spec.split(':', 4) + [''])[:5]
    cmd = [sys.executable, '-I', str(HERE / 'bench.py'), str(HERE.parent / 'bin' / engine), STACKS[stack],
           str(HERE.parent / 'runs' / f'{prefix}-{label}'), '--label', label, '--gpu', gpu,
           '--cache', str(HERE.parent / f'cache-{stack}')]
    for e in filter(None, envs.split(',')):
        cmd += ['--env', e]
    r = subprocess.run(cmd, capture_output=True, text=True)
    lines = r.stdout.splitlines()
    print(lines[0] if lines else f'{label}: FAILED {r.returncode} {r.stderr[-2000:]}', flush=True)
