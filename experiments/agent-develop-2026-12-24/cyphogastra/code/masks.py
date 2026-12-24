"""rec/masks: the outline, every filled (drawn) place of B and C, and C's map of light between the two halves (grey 128 = none, 60 steps a stop)."""
import cv2, numpy as np
from where import D, W
from hand_over import framed
from grade import wide
import matched
a = framed(np.load(D + 'alpha.npy')); f = framed(cv2.imread(D + 'fill.png', 0)); o = W + 'rec/masks/'
cv2.imwrite(o + 'outline.png', a); cv2.imwrite(o + 'b-and-c-drawn.png', f)
F = wide(matched.p); matched.p['fields'](F); g = cv2.resize(F['matched'].astype(np.float32), (6336, 9504)); g = framed(np.clip(128 + 60 * g, 1, 255).astype(np.uint8))
cv2.imwrite(o + 'c-light-between-halves.jpg', cv2.resize(g, None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA))
print('drawn %.2f %% of the animal; ground cut %d px' % (100 * ((f > 0) & (a > 127)).sum() / (a > 127).sum(), ((f > 0) & (a <= 127)).sum()))
