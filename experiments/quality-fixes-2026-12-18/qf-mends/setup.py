"""Shared by this lane: the guard, the bench of this tree, the three kept windows of the green scarab (read only), and the merge of the newer final there.

Light is in sensor steps above black, in the camera's own colours, upright. x, y are px of the upright merge; the finished file lies 44 px to the right
and begins 181 px lower."""
import sys
sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard                                                                 # noqa: E402
memguard.limit(2.5)
import json                                                                     # noqa: E402
import os                                                                       # noqa: E402
import pathlib                                                                  # noqa: E402
HERE, G = pathlib.Path(__file__).resolve().parent, pathlib.Path('G:/strehl-work/qf-mends')
STORE, BIN = pathlib.Path('G:/strehl-work/tb3-window/store3'), 'G:/strehl-work/help-run/bin'
os.environ.update(BENCH_PROGRAM=f'{BIN}/strehl-main-f09ec43b3.exe', BENCH_HISTORY=f'{BIN}/strehl-history-main-f09ec43b3.exe', BENCH_LOCKS=r'C:\strehl-scratch\impl\locks',
                  BENCH_STORE=str(G / 'store'), BENCH_HOME=str(G / 'store'), BENCH_LANE='qf-mends', LOCALAPPDATA=str(G / 'local'), APPDATA=str(G / 'roaming'),
                  TEMP=str(G / 'tmp'), TMP=str(G / 'tmp'), STREHL_DECODE_THREADS='4', STREHL_READ_AHEAD_MB='2048', STREHL_PYRAMID_WORKERS='2')
sys.path.insert(0, str(HERE.parents[2] / 'scripts'))
sys.dont_write_bytecode = True
import cv2                                                                      # noqa: E402
import numpy as np                                                              # noqa: E402
import bench                                                                    # noqa: E402
from bench import finish, fold, lost, render, stack, through, window            # noqa: E402,F401
OUT = G / 'out'
OUT.mkdir(exist_ok=True)
WINDOWS = {'one': 'scarab', 'two': '300be2a2eb35247acef07706', 'three': '0d51e8906c6fe35784abf9c0'}
FINAL = pathlib.Path('G:/strehl-work/finals-2026-12-27/green-scarab-a2-glints.tif')
MIX = pathlib.Path('G:/strehl-work/qf-scarabglints/mixed-final')                # the merge under it, and the mask of its glints
WORDS = pathlib.Path('G:/strehl-work/qf-scarabglints/final/answers.json')       # what was answered when it was finished
X, Y = 44, -181                                                                 # the finished file's address less the merge's
RIM = 256                                                                       # px of a window that a finish leaves out at a cut edge
HAZE = {'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative-contrast'}
CURE = HAZE | {'STREHL_PYRAMID_PITS': 'two-reads'}                              # the two merges that the newer final is mixed of
ONE = HAZE | {'STREHL_PYRAMID_ONE_EXPOSURE': 'on', 'STREHL_SITE_LIFT_DETAIL': 'whole'}
AFTER = {'STREHL_GLINT_LAYER_RING': 'layer', 'STREHL_GLINT_LAYER_CONSERVE': '3'}
NUMBERS = STORE / WINDOWS['three'] / 'finish.json'                              # the whole picture's own numbers
CAMERA = 'ILCE-7CR:100'


def opened(name, off=RIM):
    """All that a kept window holds, less `off` px at each cut edge."""
    w = window(STORE / WINDOWS[name]).wide
    x, y, a, b = w._rect
    W, H = w._size
    left, top, right, low = (off if x else 0), (off if y else 0), (off if x + a < W else 0), (off if y + b < H else 0)
    w._place = [x + left, y + top, a - left - right, b - top - low]
    return w


def camera(w):
    return None if w.about.get('noise') else CAMERA


def merged(w, recipe, **more):
    """One turn on the card, and the engine's own fold of the window."""
    with render.held('qf-mends', need=14):
        return fold(w, recipe, filled_by=w.build, camera=camera(w), **more)


def finished(w, light):
    with render.held('qf-mends', need=14):
        return finish(w, AFTER, light=light, measured=NUMBERS, camera=camera(w), filled_by=w.build)


def glints(w):
    """How much of the one-exposure merge the newer final has, over the window's place."""
    x, y = w.where(0, 0)
    return np.array(np.rot90(np.load(MIX / 'mask.npy', mmap_mode='r'), 1)[y:y + w.shape[0], x:x + w.shape[1]], np.float32) / 255


def base(name):
    """The merge of the newer final over the window's place, in sensor steps: made by base.py."""
    return np.load(OUT / f'base-{name}.npy')


def held_by(w, x, y, r=0):
    (a, b), (h, wide) = w.where(0, 0), w.shape
    return a + r <= x < a + wide - r and b + r <= y < b + h - r
