"""Working arrays for every other script: the developed weevil as light, the close stack in its look, the
heights on the plate's grid, and every plane placed at film size with the fold its look is fitted to."""
import sys
sys.path.insert(0, 'C:/strehl-scratch/impl/tb3-plate-and-motion/pylib')
import cv2
import numpy as np
from geomgw import master_to_plate
from reel import Reel, fold, mul
from weevil import G, RUN, close_like, look, relief, smooth_inside

main = look('plain')
np.save(G + 'plain.npy', main)
np.save(G + 'close.npy', close_like(main))
z, m = relief(main)
np.savez(G + 'relief.npz', z=z, m=m, zs=smooth_inside(z, m, 5))

W, H, c = 1080, 1350, (3680., 5470.)
s = 9900 / H                                          # plate px a film px
F = np.array([[s, 0, c[0] - s * W / 2 + s / 2 - .5], [0, s, c[1] - s * H / 2 + s / 2 - .5]])
r = Reel('gw', RUN + 'warpmap.txt', 0.9857685309056817, 199, mul(cv2.invertAffineTransform(master_to_plate()), F),
         (W, H), (1.7841797, 1., 2.5732422))
np.save(G + 'gwreel.npy', r.planes)
want = cv2.warpAffine(cv2.GaussianBlur(main, (0, 0), .42 * np.sqrt(s * s - 1)), F, (W, H),
                      flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP)
np.savez(G + 'gwlook.npz', f=fold(r), want=np.maximum(want, 0))
