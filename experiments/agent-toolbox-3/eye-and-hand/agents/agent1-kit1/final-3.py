"""final-3.png: the ring. Two feet that almost touch, the green blades, the tip of the tail."""
from picture import *

if __name__ == '__main__':
    BOX = (290, 860, 3560, 4700)
    q = picture(k0=1, box=(128, 600, 4000, 5100), tone=dict(exposure=1.35))
    q.plate('final-3.png', long_side=3000, turn=TURN, box=BOX)
