"""Every master as shown.   python -B devall.py"""
from lib import *
from dev import develop
for c in ('harsh', 'crossed'):
    for a in have(c):
        if not (SEEN / f'{c}-{a}.tiff').exists(): develop(where(c, a) / 'master.tiff', f'{c}-{a}')
