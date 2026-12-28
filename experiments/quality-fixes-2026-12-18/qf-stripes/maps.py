"""Sheets and a map of each finished picture that has the grid.   python maps.py"""
from common import *
for name, (file, *_) in FINISHED.items():
    if name != 'second chosen':
        print(name, len(stripes(file, O / 'maps' / name.replace(' ', '-')).files), flush=True)
