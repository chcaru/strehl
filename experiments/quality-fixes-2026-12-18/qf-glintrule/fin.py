"""Shared by this lane: round 3's kept windows and one run of `strehl window --finish` (qf-joinblack/round3/fin.py), with the beetle and this lane's arms.
Arrays lie in the sensor's own direction; places are upright master px."""
import pathlib as _p

_old = _p.Path(__file__).resolve().parents[1] / 'qf-joinblack/round3/fin.py'
_here, __file__ = __file__, str(_old)
exec(compile(_old.read_text(encoding='utf-8'), str(_old), 'exec'))
__file__ = _here

R3 = pathlib.Path('G:/strehl-work/qf-joinblack/fin')                              # round 3's arrays, read only
GL = pathlib.Path('G:/strehl-work/qf-glintlines/fin')                             # the glint lane's, read only, upright
ME = pathlib.Path('G:/strehl-work/qf-glintrule')
OUT = ME / 'fin'
PROGRAM = os.environ.get('GLINTRULE_PROGRAM', str(ME / 'bin/strehl-g1.exe'))
SPARE = {'STREHL_GLINT_LAYER_SPARE': 'vouched'}
SUBJECTS = ('scarab', 'dragonfly', 'beetle')
KEPT['beetle'] = B / 'store3/beetle'
SUBJECT['beetle'] = 49.2
NAMES = {'today': {}, 'today, guard': SPARE, 'rule': ONE, 'rule, guard': ONE | SPARE, 'rule, no layer': ONE | OFF}
REF = 'today, no layer'                                                           # not judged: what the guard's figures are held against
ARMS = {n: {a: (KEPT, s) for a, s in (NAMES | {REF: OFF}).items()} for n in SUBJECTS}
LINES = {'dragonfly': {'hair': (1820, 5552), 'ridge': (3155, 4707)}, 'beetle': {'lit edge': (5294, 3247)}, 'scarab': {}}
LOST = {'scarab': (4869, 4976), 'dragonfly': (3274, 3108)}
PRICE = {'scarab': (4143, 5224), 'dragonfly': (2398, 4743)}                        # the glint reviewer's sheets
NOLAYER = {'scarab': [(4316, 5044)], 'dragonfly': [(1809, 2686), (2661, 3770), (2906, 3739)]}
up = lambda a: np.rot90(a, 1)


def corner(name):
    """Upright x, y of the first pixel of the upright window."""
    X, Y, w, _ = (2 * v for v in head(name)['rect'])
    return Y, 2 * head(name)['grid'][0] - X - w
