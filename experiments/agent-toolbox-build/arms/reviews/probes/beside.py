"""The sentences BESIDE, on the page of the pit switch and of the site switch, asked of the newest program (it reads no plane)."""
from rev import *
import bench
A = sys.modules['bench.arms']; w = opened('scarab-1'); prog = A._program(None)
P, H, D, L = 'STREHL_PYRAMID_PITS', 'STREHL_PYRAMID_COARSE_EVIDENCE', 'STREHL_SITE_LIFT_DETAIL', 'STREHL_SITE_LIFT'
print('the recipe of the window:', {k: w.recipe.get(k) for k in (P, H, D, L)})
for add in ({P: 'two-reads', H: 'relative-contrast'}, {P: 'two-reads', H: None}, {P: 'two-reads', H: 'relative'}, {P: 'two-reads', H: 'relative-contrast', D: 'whole'}, {P: 'two-reads', H: 'relative-contrast', L: 'off'}, {P: None, D: 'whole'}, {P: None, D: 'whole', L: 'off'}):
    r = dict(w.recipe); [r.pop(k, None) if v is None else r.__setitem__(k, v) for k, v in add.items()]
    says = A._program_says(w, prog, r, 'card', False, 'ILCE-7CR:100', w.build, None, None); print(add, '->', 'taken' if says is None else says[:230])
