"""final.png: the whole animal, head up, 3000 px high."""
from picture import *

if __name__ == '__main__':
    q = picture()
    q.plate('final.png', long_side=3000, turn=TURN, box=(330, 100, 8900, 6200), margin=.02)
