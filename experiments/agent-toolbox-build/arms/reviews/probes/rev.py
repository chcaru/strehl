"""What every probe of this review begins with: the memory guard, the bench of the worktree, the kept windows (read only)."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(6)
import os, pathlib
TREE = pathlib.Path(os.environ.get('REVIEW_TREE', r'C:\strehl-scratch\impl\wt\tb-review-arms'))
sys.path.insert(0, str(TREE / 'scripts'))
import numpy as np
ME = pathlib.Path('G:/strehl-work/tb-review-arms'); KEPT = pathlib.Path('G:/strehl-work/tb3-window/store3')
WHOLE = pathlib.Path('G:/strehl-work/qf-pitcard/whole')
NAME = {'scarab-1': 'scarab', 'scarab-2': '300be2a2eb35247acef07706', 'scarab-3': '0d51e8906c6fe35784abf9c0', 'beetle': 'beetle', 'dragonfly': 'dragonfly'}
def opened(n, **more):
    from bench import Window
    return Window(KEPT / NAME[n], store=ME / 'store', turn=1, **more)
