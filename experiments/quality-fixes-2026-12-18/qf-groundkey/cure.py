"""The cures, each a rule that takes the key off some places. None makes a px darker than today, and none lifts anything: a place that is given
back has the light that the master holds.

    python cure.py ARM [SUBJECT ...]       writes dev/SUBJECT-ARM.tiff

How the picture is made: where the rule leaves the key's share alone, the px of the program's own picture with the key; where the rule takes
the key off wholly, the px of its picture without a key; and where the share lies between, the px of a third develop, of the master with
the ground taken out by the share. Only that third part is not the program's own work from end to end: Strehl measures the limit of its colour knee
on the whole picture, and a master with its ground at zero gives it a slightly other one (control.txt).

today    the key as it is, through this lane's port: the control
reach    idea 1, the brief's: black stays only where it can be reached from the picture's edge through black
broad    idea 2: black stays only where a disc of 40 px radius fits into it. Local: a tile needs nothing but a wider surround
flat     idea 3: black stays where the picture is FLAT. Fine structure in units of the noise (as in outline.py, but with no hand in it: the cut is
         1.5 times the ground's own 99.9 % point) closed over 20 px; ground is a flat area that touches the edge or holds FLAT_PX and more; from
         there black may go on through dark places for 40 px, so that forks between hairs stay black. All other black is given back.
"""
import os
import shutil
import sys

import cv2
import numpy as np
import tifffile

import common as K
import outline as O
from common import HT, W, WD
from develop import MASTER, develop

FLAT_PX = 13000
CLOSE, GO, C = 5, 10, 4                 # cells of 4 px
E = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1,) * 2)


def share(s):
    k = K.key_of(s)
    return K.member(K.spread(K.light(K.lum(s), k['pedestal'])), k['threshold'])


def edges(lab):
    r = np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
    return r[r > 0]


def soft(keep):
    """Cells in which the key stays -> the share of the key per px, 1 there and for 8 px round it, 0 from about 24 px on."""
    k = cv2.dilate(keep.astype(np.uint8), E(4)).astype(np.float32)
    k = cv2.GaussianBlur(k, (0, 0), 1.0, borderType=cv2.BORDER_REPLICATE)
    k = np.clip(k * 1.02 - .01, 0, 1)
    return cv2.resize(k, (WD, HT), interpolation=cv2.INTER_LINEAR)


def any_cell(m):
    return m.reshape(HT // C, C, WD // C, C).any((1, 3))


def flat_ground(s, st=None, cut=None):
    """Cells of flat ground, and the cut that was used."""
    st = O.structure(s) if st is None else st
    if cut is None:
        reg = K.seed(K.lum(s))[1]
        g = cv2.erode(K.up(reg, 8).astype(np.uint8), np.ones((17, 17), np.uint8)) > 0
        cut = 1.5 * float(np.percentile(st[:g.shape[0], :g.shape[1]][g], 99.9))
    m = st >= cut
    e = cv2.copyMakeBorder(m.astype(np.uint8), 8, 8, 8, 8, cv2.BORDER_REPLICATE)
    m = cv2.morphologyEx(e, cv2.MORPH_CLOSE, E(CLOSE))[8:-8, 8:-8] > 0
    _, lab, a, _ = O.pieces(m)
    big = a[:, 4] >= O.SMALL
    big[0] = False
    m = big[lab]
    n, lab, a, _ = O.pieces(~m, 4)
    keep = a[:, 4] * C * C >= FLAT_PX
    keep[edges(lab)] = True
    keep &= a[:, 4] * C * C >= 5000                    # a wing cell that the picture's edge cuts open
    keep[0] = False
    return keep[lab], cut


def cured(s, arm):
    m = share(s)
    if arm == 'today':
        return m
    black = m >= 1
    if arm == 'reach':
        n, lab, st, _ = O.pieces(black, 4)
        keep = np.zeros(n, bool)
        keep[edges(lab)] = True
        return m * soft(any_cell(keep[lab]))
    if arm == 'broad':
        d = cv2.distanceTransform(np.pad(black, 1, constant_values=True).astype(np.uint8), cv2.DIST_L2, 5)[1:-1, 1:-1]
        core = d > 40
        keep = cv2.distanceTransform((~core).astype(np.uint8), cv2.DIST_L2, 5) <= 40
        return m * soft(any_cell(keep & black))
    g, cut = flat_ground(s)
    dark = any_cell(black)
    r = g.copy()
    for _ in range(GO):
        r |= (cv2.dilate(r.astype(np.uint8), E(1)) > 0) & dark
    print(s, 'cut %.1f, flat ground %.2f %% of the frame, with its reach %.2f %%' % (cut, 100 * g.mean(), 100 * r.mean()), flush=True)
    return m * soft(r)


def write_master(s, m, path):
    """The master with the ground taken out exactly as the program does it: v (1 - m)."""
    shutil.copyfile(MASTER[s], path)               # a copy in this lane's folder, with every tag as it was
    v = tifffile.memmap(path, mode='r+')
    for y in range(0, HT, 528):
        v[y:y + 528] *= (1 - m[y:y + 528])[..., None]
    v.flush()
    del v


if __name__ == '__main__':
    arm = sys.argv[1]
    for s in sys.argv[2:] or K.SUBJ:
        p = W / 'own' / ('%s-%s-master.tiff' % (s, arm))
        m = cured(s, arm)
        write_master(s, m, p)
        try:
            develop(s, arm, p)
        finally:
            os.remove(p)
        if arm == 'today':
            continue
        t = share(s)
        o, on, off = tifffile.memmap(W / 'dev' / ('%s-%s.tiff' % (s, arm)), mode='r+'), K.dev(s, 'on'), K.dev(s, 'off')
        third = 0
        for y in range(0, HT, 528):
            i = slice(y, y + 528)
            same, none = m[i] == t[i], m[i] <= 0
            o[i] = np.where(same[..., None], on[i], np.where(none[..., None], off[i], o[i]))
            third += int((~same & ~none).sum())
        o.flush()
        print(s, arm, 'px of the third develop: %.4f %%' % (100 * third / m.size), flush=True)
