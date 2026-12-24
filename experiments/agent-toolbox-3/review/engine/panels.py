"""Which masters do the panels of picture 8 (revision e522c65e0) show? The panels against each arm's own crop, after the
same JPEG coding.   python -B panels.py <into-the-glare.jpg>   (read only)"""
import io, pathlib, sys
import numpy as np
from PIL import Image
g = Image.open(sys.argv[1]).convert('RGB')
h = Image.open(pathlib.Path(__file__).with_name('pictures') / 'picture-3-and-the-rule-on-main.png').convert('RGB')
def coded(im):
    b = io.BytesIO(); im.save(b, 'JPEG', quality=92); return np.asarray(Image.open(b).convert('L')).astype(float)
arms = dict(zip(('today, restoration off', 'today, restoration on', 'haze rule', 'haze rule with floor', 'the program'),
                [coded(h.crop((i * 410, 0, i * 410 + 400, 400))) for i in range(5)]))
for name, at in (('top left', (0, 0)), ('bottom left', (0, 410)), ('bottom right', (410, 410))):
    p = np.asarray(g.crop((*at, at[0] + 400, at[1] + 400)).convert('L')).astype(float)
    print(name, ', '.join('%s %.2f' % (k, np.sqrt(((p - v) ** 2).mean())) for k, v in arms.items()))
