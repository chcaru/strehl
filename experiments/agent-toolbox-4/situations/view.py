"""Views of finished masters, read only. Four threads at most."""
import os
os.environ["OMP_NUM_THREADS"] = "4"
import sys
import cv2
import numpy as np
import tifffile
cv2.setNumThreads(4)
R = "C:/strehl-scratch/impl/restack/"
M = {"dragonfly": R + "dragonfly/master.tiff",
     "butterfly": R + "published-backup/butterfly/master.tiff",
     "weevil": R + "glitter-weevil/master.tiff"}
OUT = "G:/strehl-work/tb4-situations/"


def srgb(x):
    x = np.clip(x, 0, 1)
    return np.where(x <= 0.0031308, 12.92 * x, 1.055 * x ** (1 / 2.4) - 0.055)


def save(name, a):
    cv2.imwrite(OUT + name, (srgb(a)[..., ::-1] * 255 + .5).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 92])


if __name__ == "__main__":
    for n, p in M.items():
        with tifffile.TiffFile(p) as t:
            pg = t.pages[0]
            print(n, pg.shape, pg.dtype, str(pg.description)[:400])
        m = tifffile.memmap(p, mode="r")
        s = np.asarray(m[::4, ::4]).astype(np.float32)
        q = np.percentile(s, [0, .1, 1, 5, 25, 50, 75, 90, 95, 99, 99.9, 100], axis=(0, 1))
        print(np.round(q, 4).T)
        c = np.asarray(m[:300, :300]).reshape(-1, 3)
        print("corner", c.mean(0), c.std(0))
        small = cv2.resize(np.asarray(m), (m.shape[1] // 6, m.shape[0] // 6), interpolation=cv2.INTER_AREA)
        np.save(OUT + n + "-6.npy", small)
        g = 0.5 / np.percentile(small.max(2), 97)
        save(n + "-flat.jpg", small * g)
        save(n + "-flat-up4.jpg", small * g * 16)
        print(n, "gain", g)
