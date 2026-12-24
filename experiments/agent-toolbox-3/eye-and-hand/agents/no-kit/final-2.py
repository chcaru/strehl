"""final-2.py: master.npy -> final-2.png. Shield, scutellum and the beginning of the net, close."""
from beetle import Board, finish
import sys
b = Board(530, 270, 1200, 800, 2.5).load()
z = b.render(dustk=3.2, crumbk=6., headglints=.6)        # close up the texture of the shell is worth more than cleanliness
im = finish(z, 3000, 2000, 'final-2.png')
print(im.shape)
