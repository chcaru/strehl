"""B-deep: the showpiece with the bar's depth of colour. The skin falls to near black, so that the colour left stands pure against it;
the mirrors keep their relief; a little light along the rim holds the outline."""
import cv2, numpy as np
from grade import curve, ss, g
from hand import SHOWPIECE_DEEP as H
import showpiece as s


def fields(F):
    s.fields(F, H); X = F['m']; far = cv2.distanceTransform((X > .5).astype(np.uint8), cv2.DIST_L2, 5)
    Y = np.arange(X.shape[0], dtype=np.float32)[:, None]; end = ss(Y, *H['sink'][:2])
    F['gain'] = (F['gain'] + H['rim'][0] * np.exp(-(far / H['rim'][1]) ** 2) * (1 - F['leg']) * (1 - end)).astype(np.float32)
    F['calm'] = np.broadcast_to(1 - H['calm'] * end, X.shape).astype(np.float32)


p = dict(H['num'], source='clean-deep.npy', fields=fields, own=s.limb_colour, T=curve(H['T']), tone=curve(H['tone']))
