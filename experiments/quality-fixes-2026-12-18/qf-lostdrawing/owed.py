"""The folds of question 4 that were still owed when the queue grew long: all under one ticket.   python -B owed.py [control]"""
from common import *
from folds import make
owed = {'scarab': ('today', 'haze', 'haze from 1', 'pits', 'one exposure', 'no clamp', 'winner today', 'per level'),
        'beetle': ('per level',), 'dragonfly': ('per level',)}                  # two-reads refuses the haze rule from size 1
if sys.argv[1:] == ['control']:
    owed = dict.fromkeys(owed, ('no lift',))                                    # the per-size hull needs the site lift off: its control
with held('window folds owed'):
    for name, whats in owed.items():
        for what in whats:
            try:
                make(name, what)
            except Exception as why:
                print(name, what, 'FAILED', str(why)[-600:], flush=True)
