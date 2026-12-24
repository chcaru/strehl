"""final-2.png: the city. The wing cases from the thorax down, filling the frame, worked out at native size."""
from picture import *

if __name__ == '__main__':
    BOX = (4130, 2170, 3230, 2200)
    q = picture(k0=1, box=(3900, 1900, 3800, 2800), pits=1.35, top=.5, fall=2., tone=dict(exposure=.8, contrast=1.6, white=6.5))
    q.plate('final-2.png', long_side=3000, turn=TURN, box=BOX)
