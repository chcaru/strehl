"""Lane p4-proto: shared set-up. Imports the research round's prototype (rig/exactassembly.py) unchanged and
points its scratch at this lane's folder. Nothing here writes outside C:/strehl-scratch/impl/p4-proto.
"""
import os
import pathlib
import sys

SCR = pathlib.Path(os.environ.get('P4_SCRATCH', 'C:/strehl-scratch/impl/p4-proto'))   # override for a re-run
os.environ['AUDIT_SCRATCH'] = str(SCR / 'audit-tmp')
HERE = pathlib.Path(__file__).resolve().parent
RIG = HERE.parents[1] / 'frontier-2026-12-10' / 'rig'
sys.path.insert(0, str(RIG))
sys.path.insert(0, str(RIG.parent / 'fusion'))

import exactassembly as ea  # noqa: E402

ea.SCR = SCR
STACK = 'C:/strehl-scratch/frontier/caps/stack-1796906514061-8919'
