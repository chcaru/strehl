"""The two controls that fail.py did not make fire by an input: the known blur, and the known strength. Long waves alone, in strong light."""
from fail import *
print('-----')
for L in (30, 60, 90):
    s = 6000 + 5000 * np.sin(2 * np.pi * i / L) * np.sin(2 * np.pi * j / L)
    show(f'waves of {L} px alone, bright', T.Made(s, noise=.02, soft=6.), cell=24)
