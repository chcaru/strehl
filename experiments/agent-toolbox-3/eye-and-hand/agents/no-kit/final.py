"""final.py: master.npy -> final.png. The whole beetle, upright, on black."""
from beetle import Board, finish
import numpy as np, cv2
b = Board().load()
z = b.render()
print('share of canvas healed of dust: %.2f %%' % (100 * b.healed))
# a little more ground around it than the board has
z = cv2.copyMakeBorder(z, 90, 90, 68, 68, cv2.BORDER_CONSTANT, value=(0, 0, 0))
im = finish(z, 2250, 3000, 'final.png')
print(im.shape, 'corner', im[0, 0], 'exact black: %.1f %%' % (100 * (im.max(-1) == 0).mean()))
