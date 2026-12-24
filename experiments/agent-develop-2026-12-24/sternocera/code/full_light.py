"""In full light: the shell as if lamps stood all round it. The skin comes up so that its own hues can be read from rim to rim:
violet and copper flanks, blue shoulder, green shield, brown back. The mirrors are held back to leave it room."""
from grade import curve
from hand import FULL_LIGHT as H
import showpiece as s
p = dict(H['num'], source='clean.npy', fields=lambda F: s.fields(F, H), own=s.soft_faults, T=curve(H['T']), tone=curve(H['tone']))
