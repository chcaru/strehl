"""finals.py: the settings of each finished picture. The hand-set places are in hands.py; these are the numbers that hold everywhere."""
from light import P0
BASE = {**P0, **dict(mid=1.2, fine=1.15, pale=1.3, roll=1.5, top=.982, white=0., gleam=1.9, relief=.12, chroma=1.05)}
A = {**BASE, **dict(ev=4.1, press=.90, toe=.11)}                                          # everything shown, even light
B = {**BASE, **dict(ev=4.1, press=.78, toe=.16, mid=1.3, fine=1.2, pale=1.7, gold=.08)}   # one lamp over a round back
C = {**BASE, **dict(ev=5.0, press=.84, toe=.2, pale=1., chroma=1.)}                       # the head

