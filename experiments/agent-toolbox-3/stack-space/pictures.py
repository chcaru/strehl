"""Builds the pictures of the note from the results in G:/strehl-work/tb3-stack-space. python -B pictures.py [NAME ...]; captions.txt says what each is."""
import sys

import cv2
import numpy as np

import columns as C
import look
import sheet
import view

OUT = 'pictures/'
GW = 'C:/strehl-scratch/impl/restack/glitter-weevil/master.tiff'
R = 'G:/strehl-work/tb3-stack-space/render/'
WE, ST, DR = (2.2, .0008), (2.5, .0005), (2.0, .004)           # exposure in stops, black: one pair a subject, for every arm


def half(subject, name, look_, rect=None, long=None):
    v = sheet.get(subject, name, rect)
    v = v if name == 'engine' else v @ sheet.matrix(subject).T
    return look.show(look.fitin(v, long) if long else v, None, *look_)


def row(ims, names):
    return look.row([look.label(i, n) for i, n in zip(ims, names)])


def weevil_focus():
    n = 'today: everything sharp', 'chosen: the back sharp, the rest falls away'
    look.save(OUT + 'weevil-focus.jpg', row([half('weevil', k, WE, long=1700) for k in ('engine', 'stage')], n), 90)
    names = 'the engine', 'back in focus', 'face in focus'
    look.save(OUT + 'weevil-focus-crops.jpg', look.grid([row([half('weevil', k, WE, r) for k in ('engine', 'stage', 'portrait')], names) for r in ((1080, 1250, 400, 400), (2300, 2400, 400, 400), (880, 1010, 400, 400))]), 93)


def weevil_rack():
    f = lambda a: look.label(half('weevil', 'r' + a, WE, long=1000), 'focus on plane ' + a)      # noqa: E731
    look.save(OUT + 'weevil-one-reading-six-pictures.jpg', look.grid([look.row([f(a) for a in q]) for q in (('45', '68', '90'), ('112', '134', '157'))]), 90)


def glow():
    look.save(OUT + 'weevil-own-glow.jpg', row([half('weevil', k, WE, long=1300) for k in ('rfold', 'glow-45', 'glow30')], ('all from the surface', 'coarse light from 45 planes behind', 'coarse light from 30 planes in front')), 90)


def wings():
    p = lambda k, r=None, long=None: look.show((lambda v: look.fitin(v, long) if long else v)(np.array(np.load(R + 'part-%s.npy' % k, mmap_mode='r')[slice(r[1], r[1] + r[3]) if r else slice(None), slice(r[0], r[0] + r[2]) if r else slice(None)])), None, *DR)      # noqa: E731
    look.save(OUT + 'dragonfly-parted.jpg', row([p(k, long=1650) for k in ('both', 'left', 'right')], ('as captured', 'the near wing taken away', 'the far wing taken away')), 90)
    names = 'the engine', 'both layers added', 'far wing alone', 'near wing alone'
    look.save(OUT + 'dragonfly-parted-crops.jpg', look.grid([row([p(k, r) for k in ('both', 'sum', 'left', 'right')], names) for r in ((1330, 300, 400, 400), (1500, 1950, 400, 400), (1360, 1250, 400, 400))]), 93)


# The engine enlarges each render until every plane covers the frame, so a bend also changes the size of the whole picture.
# These are the factors its logs print; all arms are brought to one framing here, or the enlargement would pass for parallax.
COVER = dict(near=.9620, far=.9790, left=.9812, right=.9733, close=.9296, captured=.9858)


def bends():
    path = lambda k: GW if k == 'captured' else R + 'weevil-%s/master.tiff' % k      # noqa: E731

    def whole(k, long=1300):
        v = view.load(path(k))
        q = .9620 / COVER[k]
        h, w = (int(round(n * q)) for n in v.shape[:2])
        y, x = (v.shape[0] - h) // 2, (v.shape[1] - w) // 2
        return look.show(look.fitin(v[y:y + h, x:x + w], long), None, *WE)

    def native(k, r):                                            # the same place of the subject, nothing resized
        q = COVER['captured'] / COVER[k]
        cx, cy = r[0] + 200 - 3168, r[1] + 200 - 4752
        o = int(round(cx * q + 3168 - 200)), int(round(cy * q + 4752 - 200))
        print(k, 'origin', o)
        return look.show(view.load(path(k), (*o, 400, 400)), None, *WE)
    look.save(OUT + 'weevil-distance.jpg', row([whole(k) for k in ('near', 'captured', 'far')], ('from further away', 'as captured', 'from closer')), 90)
    rects = (3600, 1640, 400, 400), (3300, 1900, 400, 400)
    look.save(OUT + 'weevil-distance-crops.jpg', look.grid([row([native(k, r) for k in ('near', 'captured', 'far', 'close')], ('from further away', 'as captured', 'from closer', 'three times as far: fails')) for r in rects]), 93)
    look.save(OUT + 'weevil-stereo-cross-eyed.jpg', look.row([whole('left'), whole('right')]), 90)


def glare():
    n = 'the engine', 'least light near the surface', 'most light near the surface'
    look.save(OUT + 'sternocera-glare-to-fire.jpg', row([half('sternocera', k, ST, long=1500) for k in ('engine', 'matte', 'jewel')], n), 90)
    look.save(OUT + 'sternocera-glare-to-fire-crops.jpg', look.grid([row([half('sternocera', k, ST, r) for k in ('engine', 'fold', 'matte', 'jewel')], ('the engine', "prototype, engine's rule", 'least light', 'most light')) for r in ((1150, 1500, 400, 400), (1000, 1900, 400, 400), (900, 2550, 400, 400))]), 93)


def planes():
    import weave as W
    M = np.load(C.ROOT / 'weevil' / 'matrix.npy')
    st = W.Stack('dragonfly', (2950, 1380, 420, 300))
    look.save(OUT + 'dragonfly-planes.jpg', look.grid([look.row([look.label(look.show(look.up(st.plane(z)) @ M.T, None, 0., .0015), 'plane %d' % z) for z in r]) for r in ((2, 14, 26, 40, 55), (70, 80, 90, 105, 130))]), 93)


if __name__ == '__main__':
    cv2.setNumThreads(3)
    for k in sys.argv[1:] or ('weevil_focus', 'weevil_rack', 'glow', 'wings', 'bends', 'glare', 'planes'):
        globals()[k]()
        print(k, flush=True)
