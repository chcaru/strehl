"""The orange legs and feelers, guessed from their colour at a quarter of the size: legs.npz, 0 to 1. The look lays them darker than the body.
The threshold on colour may flip a whole piece on another merge, and the light with it by over a stop: so another merge is held to
the chosen map, and each piece where the two differ is asked about."""
import cv2, numpy as np
from place import D
from grade import g, disc
q = np.load(D + 'quarter.npy'); h, w = q.shape[:2]
X, Y = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))
leg = ((q[..., 0] > 1.25 * np.maximum(q[..., 1], q[..., 2])) & (q[..., 0] > 14)).astype(np.float32)
leg = g(cv2.morphologyEx(cv2.morphologyEx(leg, cv2.MORPH_OPEN, disc(9)), cv2.MORPH_CLOSE, disc(12)), 2)      # they are orange
leg = leg * ((X < 330) | (X > 1290) | (Y < 420) | (Y < 560) & (abs(X - 800) > 200))
np.savez_compressed(D + 'legs.npz', leg.astype(np.float32))
