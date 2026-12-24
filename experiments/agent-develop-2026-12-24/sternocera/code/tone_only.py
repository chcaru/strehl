"""Tone only: one curve by the level of each part, one for the fine grain, one for colour, the same everywhere on the animal.
No place is treated by hand, nothing is cleaned, every pixel stays where it was captured. The only hand is the outline (mask2.py)."""
from grade import curve
from hand import TONE_ONLY as H
p = dict(H['num'], source='up.npy', T=curve(H['T']), tone=curve(H['tone']))
