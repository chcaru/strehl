"""Shared by the scripts of this lane: the guard, the kept windows (read only), and the bench of this tree.

The store of the kept windows, the scratch folder and the finished pictures are named by the environment, or stand at the lane's own."""
import sys
sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard                                                                 # noqa: E402
memguard.limit(6)
import os                                                                       # noqa: E402
import pathlib                                                                  # noqa: E402
HERE = pathlib.Path(__file__).resolve().parent
G = pathlib.Path(os.environ.get('NEAR_SCRATCH', 'G:/strehl-work/tb-near'))
KEPT = pathlib.Path(os.environ.get('NEAR_WINDOWS', 'G:/strehl-work/tb3-window/store3'))
os.environ.setdefault('BENCH_PROGRAM', 'G:/strehl-work/help-run/bin/strehl-main-dd47e97d3.exe')
os.environ.setdefault('BENCH_LOCKS', r'C:\strehl-scratch\impl\locks')
os.environ.update(BENCH_STORE=str(G / 'store'), BENCH_HOME=str(G / 'home'), BENCH_LANE='tb-near', LOCALAPPDATA=str(G / 'local'),
                  APPDATA=str(G / 'local'), TEMP=str(G / 'tmp'), TMP=str(G / 'tmp'), STREHL_DECODE_THREADS='4', STREHL_READ_AHEAD_MB='2048',
                  STREHL_PYRAMID_WORKERS='2')
sys.path.insert(0, str(HERE.parents[2] / 'scripts'))
import numpy as np                                                              # noqa: E402
import bench                                                                    # noqa: E402
from bench import drawing, finish, fold, judge, lost, render, seam, window      # noqa: E402,F401

SCARAB = 'scarab', '300be2a2eb35247acef07706', '0d51e8906c6fe35784abf9c0'       # three places of the green scarab
OUT = G / 'out'


def opened(name, off=0):
    """All that a kept window holds, less `off` px at each cut edge."""
    w = window(KEPT / name).wide
    x, y, a, b = w._rect
    W, H = w._size
    left, top, right, low = (off if x else 0), (off if y else 0), (off if x + a < W else 0), (off if y + b < H else 0)
    w._place = [x + left, y + top, a - left - right, b - top - low]
    return w


def card(what, need=14):
    """A turn on the graphics card."""
    return render.held('tb-near ' + what, need=need)
