"""qf-step34: the three whole-frame audits in one lock turn (run through lockrun.py).

    python -I audits.py
"""
import os
import subprocess
import sys

D = r'C:\strehl-scratch\impl\wt\qf-step34\experiments\quality-fixes-2026-12-18\qf-step34\scripts\audit.py'
R = r'C:\strehl-scratch\impl\qf-step34\runs'
A = r'C:\strehl-scratch\impl\qf-step34\audit'
DEPTH = R + r'\s17-def\result.depth.tif'
JOBS = [
    ('off-cg', {'AUDIT_CBRT': '1', 'AUDIT_GLINT': '0.8'}, R + r'\s17-off',
     ['s34=' + R + r'\s34-off:2', 's68=' + R + r'\s68-off:4', 'plants']),
    ('giv-cg', {'AUDIT_CBRT': '1', 'AUDIT_GLINT': '0.8'}, R + r'\s17-giv',
     ['s34=' + R + r'\s34-giv:2', 's68=' + R + r'\s68-giv:4', 'plants']),
    ('giv-lin', {'AUDIT_CBRT': '0', 'AUDIT_GLINT': '0'}, R + r'\s17-giv',
     ['s34=' + R + r'\s34-giv:2', 's68=' + R + r'\s68-giv:4']),
]
for name, extra, ref, arms in JOBS:
    env = dict(os.environ)
    env.update(extra)
    with open(os.path.join(A, name + '.out'), 'w', encoding='utf-8') as f:
        rc = subprocess.run([sys.executable, '-I', D, os.path.join(A, name), ref, DEPTH, *arms], env=env, stdout=f,
                            stderr=subprocess.STDOUT).returncode
    print(name, 'exit', rc, flush=True)
