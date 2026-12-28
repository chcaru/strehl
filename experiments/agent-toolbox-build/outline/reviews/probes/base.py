import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import cv2, numpy as np, tifffile
G = 'G:/strehl-work/'; O = G + 'tb-review-outline/'
def mm(p):
    try: return tifffile.memmap(p, mode='r')
    except ValueError: return tifffile.TiffFile(p).asarray(out='memmap')
CH = G + 'finals-2026-12-26/green-scarab-a2.tif'; NEW = G + 'qf-scarabglints/final/green-scarab-a2-glints.tif'
M0 = G + 'qf-c27/masters/green-scarab/ring-floor-hits/master.tiff'; M1 = G + 'qf-scarabglints/mixed-final/master.tiff'
up = lambda p: np.rot90(mm(p), 1)                    # a master upright, as measure.py turns it
def dev(c, gain=1.):                                  # a master's light to a look: the finish's own tone is not copied
    v = np.clip(np.asarray(c, np.float32) * gain, 0, 1); return (np.where(v <= .0031308, 12.92 * v, 1.055 * v ** (1 / 2.4) - .055) * 255).astype(np.uint8)
def eight(c): return (np.asarray(c) / 257).round().astype(np.uint8)
def soft(c, g):                                       # a master's light with a shoulder, so that bright yellow does not clip
    v = np.maximum(np.asarray(c, np.float32), 0) * g; v = v / (1 + v.max(-1, keepdims=True) * .9); return dev(v)
def big(a, k): return a.repeat(k, 0).repeat(k, 1)
