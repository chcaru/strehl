"""Shared by this lane: the guard, the kept windows and the arms of `qf-scarabfine` (its scripts, its folder on G: read only), my own scratch.
A picture here is a master's light, upright, 1.0 = where the long exposure clips (14,848 DN above black)."""
import sys
sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard                                                                 # noqa: E402
memguard.limit(4)
import os, pathlib                                                              # noqa: E401,E402
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(1, str(HERE.parent / 'qf-scarabfine'))
from common import *                                                            # noqa: E402,F401,F403
import common                                                                   # noqa: E402
OLD, G = common.G, pathlib.Path('G:/strehl-work/qf-scarabglints')
os.environ.update(BENCH_STORE=str(G / 'store'), BENCH_HOME=str(G / 'home'), BENCH_LANE='qf-scarabglints', LOCALAPPDATA=str(G / 'local'),
                  APPDATA=str(G / 'local'), TEMP=str(G / 'tmp'), TMP=str(G / 'tmp'))
import arms                                                                     # noqa: E402    it keeps the old folder, to read
PROGRAM = 'G:/strehl-work/help-run/bin/strehl-main-6fb285dc6.exe'                # main with STREHL_SITE_LIFT_DETAIL; read only
common.BIN = os.environ['BENCH_PROGRAM'] = PROGRAM
common.G = G                                                                    # what a call writes goes to mine
ON = os.environ.get('GLINTS', 'both2')                                          # which arm lies over the cure: both2, `on` with `whole`; on, without it
MASTER = {'today': WHOLE / 'scarab-unset/master.tiff', 'cure': WHOLE / 'scarab-cure3/master.tiff'}


def strip(file, y, x, h, w):
    """h x w px of a whole master at y, x of the upright picture, float32. The file is mapped, never read whole."""
    S = J._photograph(pathlib.Path(file))
    return np.array(np.rot90(J.ph.opened(S.master), S.turn)[y:y + h, x:x + w], np.float32)


def shots(name):
    """The two sharp shots of each cell, as `qf-scarabfine` keeps them: steady green."""
    common.G = OLD
    try:
        return common.shots(name)
    finally:
        common.G = G
