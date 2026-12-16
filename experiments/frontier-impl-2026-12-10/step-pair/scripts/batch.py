"""Lane step-pair: the renders, in batches, one at a time through render.py.

    python -I batch.py <batch> [tag ...]

Every render reads the c16 package's CLI in place. Arms are plan-form folders built by arm.py (hard links) in
C:/strehl-scratch/impl/step-pair/arms; P renders from its own capture folder (the product path).
Batches:
- product: as installed (restoration as the product decides, highlight fusion on);
- off: STREHL_OPTICAL_RESTORE=off (the step alone, restoration made equal by removing it);
- fit: the same restoration for every arm: F1's fitted cutoffs and target sigma given;
- diag: the restoration's clip level forced (STREHL_RESTORE_CLIP) on F1 and F2, to find why F2 kept 8 tiles;
- nofuse: restoration off and highlight fusion off (the step alone with no highlight groups).
"""
import pathlib
import subprocess
import sys

EXE = r'C:\strehl-scratch\impl\integration\c16\package\strehl-cli.exe'
ARMS = pathlib.Path('C:/strehl-scratch/impl/step-pair/arms')
P = r'C:\strehl-scratch\impl\rig\caps\night7\stack-1797424137435-52011'
HERE = pathlib.Path(__file__).resolve().parent
OFF = ['STREHL_OPTICAL_RESTORE=off']
FIT = ['STREHL_OPTICAL_RESTORE_CUTOFF=0.646,0.724,0.833', 'STREHL_OPTICAL_RESTORE_SIGMA=0.61']


def arm(name):
    return str(ARMS / name)


ALL = ['F1', 'C1', 'F2', 'F1k2', 'F1k3', 'F1k4', 'F2k2', 'F2k3', 'F2k4']
BATCHES = {
    'product': [(a, arm(a), []) for a in ['F1', 'C1', 'F2']] + [('P', P, [])]
               + [(a, arm(a), []) for a in ['F1k3', 'F2k3', 'F1k2', 'F2k2', 'F1k4', 'F2k4', 'C1g2']],
    'off': [(a + '-off', arm(a), OFF) for a in ALL] + [('P-off', P, OFF), ('C1g2-off', arm('C1g2'), OFF)],
    'fit': [(a + '-fit', arm(a), FIT) for a in ['F1', 'C1', 'F2', 'F1k3', 'F2k3', 'F1k2', 'F2k2']]
           + [('P-fit', P, FIT)],
    'diag': [('F1-clipbase', arm('F1'), ['STREHL_RESTORE_CLIP=base']),
             ('F2-clipfused', arm('F2'), ['STREHL_RESTORE_CLIP=fused']),
             ('C1-clipbase', arm('C1'), ['STREHL_RESTORE_CLIP=base'])],
    'nofuse': [(a + '-nofuse', arm(a), OFF + ['STREHL_HIGHLIGHT_FUSION=off']) for a in ['F1', 'C1', 'F2', 'F1k3']],
}

name = sys.argv[1]
only = set(sys.argv[2:])
for tag, cap, envs in BATCHES[name]:
    if only and tag not in only:
        continue
    r = subprocess.run([sys.executable, '-I', str(HERE / 'render.py'), tag, EXE, cap] + envs)
    print('batch', name, tag, 'exit', r.returncode, flush=True)
