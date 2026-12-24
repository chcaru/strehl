"""How much of picture 2's gain do today's three sliders give? Reads language/pictures/jewel-whole.jpg (three arms side by side:
Develop today; Exposure +3, Highlights and Whites -100; the text). Codes of 255, grey = mean of the channels. Same places in all arms."""
import numpy as np
from PIL import Image
f = 'C:/strehl-scratch/impl/wt/tb3-synthesis/experiments/agent-toolbox-3/language/pictures/jewel-whole.jpg'
a = np.asarray(Image.open(f).convert('RGB'), np.float32)
gap = 8
w = (a.shape[1] - 2 * gap) // 3
arm = [a[:, k * (w + gap):k * (w + gap) + w] for k in range(3)]
H = a.shape[0]
P = {'wing case, left low': (.20, .72, .25, .2), 'wing case, right low': (.60, .72, .2, .2), 'shield': (.35, .28, .35, .1), 'green mirror': (.29, .545, .06, .05),
     'cyan mirror': (.70, .50, .06, .05), 'ground (control)': (.45, .05, .15, .08)}
print(a.shape, w)
for n, (x, y, ww, hh) in P.items():
    r = [v[int(y * H):int((y + hh) * H), int(x * w):int((x + ww) * w)] for v in arm]
    print('%-22s' % n, 'median', [round(float(np.median(v.mean(-1))), 1) for v in r], 'p90', [round(float(np.percentile(v.mean(-1), 90)), 1) for v in r],
          'spread p5..p95', [round(float(np.ptp(np.percentile(v.mean(-1), [5, 95]))), 1) for v in r])
