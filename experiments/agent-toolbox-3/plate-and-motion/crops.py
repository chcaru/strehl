"""The committed crops: python crops.py. Native pixels, nothing resized; origins in captions.txt."""
import numpy as np, tifffile, shutil
from PIL import Image
D = 'G:/strehl-work/tb3-plate-and-motion/'
S = 'C:/strehl-scratch/impl/tb3-plate-and-motion/'
def row(f, at, n=400):
    a = tifffile.imread(D + f)
    return np.concatenate([(a[y:y + n, x:x + n] >> 8).astype('u1') for x, y in at], 1)
at = [(1500, 3000), (2980, 880), (3000, 2900), (1050, 5180)]
Image.fromarray(np.concatenate([row('weevil-plate.tif', at), row('weevil-paper.tif', at)])).save('pictures/plates-native.png')
Image.fromarray(row('drawer.tif', [(1150, 1250), (2800, 1100), (4300, 1500)])).save('pictures/drawer-native.png')
shutil.copy(D + 'drawer.jpg', 'pictures/drawer.jpg')
for f in ('ground-whole.jpg', 'ground-antenna-4400-2560.png', 'ground-claw-2700-9300.png', 'angle-head-440-190.png', 'angle-knee-240-860.png', 'pair-crossed.jpg'):
    shutil.copy(S + f, 'pictures/' + f)
t = np.array(Image.open(S + 'turn.png'))
Image.fromarray(np.concatenate([np.concatenate([t[y:y + 330, x + k * 1080:x + k * 1080 + 330] for k in (0, 1, 2)], 1) for x, y in ((420, 170), (230, 760), (640, 700))])).save('pictures/turn-crops.png')
