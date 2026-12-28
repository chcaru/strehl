"""The scarab's candidate: the newer final's merge, and where the grid is left the one-exposure merge over it.   python candidate.py places|mix|finish"""
from common import *
import importlib.util
import os
os.environ.setdefault('REMAKE_WORK', str(O / 'tmp'))
one = importlib.util.spec_from_file_location('hand', pathlib.Path(__file__).resolve().parent.parent / 'qf-scarabglints/hand.py')
hand = importlib.util.module_from_spec(one)
one.loader.exec_module(hand)                                    # the places that the lane before held back by hand
# By the px of the newer final. The first candidate laid the second render over all 44 cells. At these seven the grid stayed: the second
# render has it too, so nothing is laid there. Two lie at the black ground, and the finish then drew their rim anew: they stay too.
NO_GAIN = {(1836, 3340), (1900, 2660), (3004, 1628), (3252, 3180), (4524, 2300), (3732, 1572), (3732, 1580)}
AT_THE_RIM = {(540, 4268), (4764, 3068)}
NARROW = {(1780, 2428), (1780, 2436)}                           # near the rim: 4 px round the cell and not 12
# Looked at one by one in the second candidate (eye.py): here the second render was worse than the grid, or changed nothing.
WORSE = {(1884, 3204): 'a false green arc, and a white bar goes grey', (3364, 1516): 'two specks go, and the shot has them', (1892, 2796): 'no gain'}
SPECKS = [(3949, 5321, 4, 0, 'a white speck turns into a ring'), (3698, 2413, 4, 0, 'a green speck goes, and the shot has it'),
          (3205, 4948, 4, 0, 'white specks go dim'), (4242, 4050, 6, 0, 'a violet rim beside a blue scale'),
          # The three that a second reader found (specks.py): only the newer merge has the first two, and light of all three colours is in them.
          (2144, 5302, 4, 0, 'a white speck goes, no shot is kept'), (2780, 5079, 4, 0, 'a white speck goes dim, no shot is kept'),
          (3143, 2451, 5, 0, 'two specks go dim, and the shot has them'),
          # Five more of the kind, found when every mended place was searched for them (lost-specks.py). The shots have the first two.
          (4465, 4640, 4, 0, 'a pale speck goes dim, and the shot has it'), (4485, 3132, 4, 0, 'a faint speck goes, and the shot has it'),
          (3216, 4960, 4, 0, 'a white speck goes dim'), (2152, 5309, 5, 0, 'two light points at the rim of a disc go'), (2813, 4530, 5, 0, 'a light dome goes dim'),
          # Eight that the second reader found over every changed px. The shots have the first three, and show three more weakly.
          (2961, 2030, 4, 0, 'an orange point goes, and the shot has it'), (4117, 5091, 4, 0, 'a yellow point goes, and the shot has it'),
          (2993, 2865, 4, 0, 'a yellow point goes dim, and the shot has it'), (3953, 5331, 4, 0, 'a pale point goes dim'), (3942, 5321, 4, 0, 'a point goes'),
          (3984, 5133, 4, 0, 'a point goes dim'), (2168, 4494, 5, 0, 'pale points go'), (2821, 4526, 4, 0, 'a pale green point goes dim'),
          # Eight more that lost-specks.py, written anew in his way, names, and that an eye takes for points and not for the grid or its glow.
          (3162, 2465, 4, 0, 'an orange point goes dim'), (2813, 4523, 4, 0, 'a pale point goes dim'), (3393, 5546, 4, 0, 'a point beside a glint goes'),
          (3221, 4959, 4, 0, 'a point goes dim'), (2811, 4514, 4, 0, 'an orange point goes dim'), (3987, 5148, 4, 0, 'a point at the rim of a glint goes dim'),
          (4476, 3134, 4, 0, 'a faint point goes dim'), (2990, 2829, 3, 0, 'a pale green point goes a little dim, and the shot has it'),
          # Three faint ones that the second reader's last look found. The shots have the first; both renders have the other two.
          (4466, 3149, 4, 0, 'a faint point goes dim, and the shots have it'), (2842, 4525, 4, 0, 'a faint point goes dim'), (3166, 5402, 4, 0, 'a faint point goes dim')]
PLACES, NEW, TIF = O / 'out/places.json', O / 'final/merge', O / 'final/green-scarab-a2-no-grid-CANDIDATE.tif'


def places():
    """Cells of the newer final, by the call and by the reviewer's measure, by the px of the merge."""
    mine = json.loads((O / 'out/survey.json').read_text())
    theirs = [c for c in json.load(open(G / 'tb-review-outline/probes/g4.json'))['newer'] if np.isfinite(c[3])]
    got = {(c['x'] - 44, c['y'] + 181): 'call' for c in mine['scarab newer']['cells']}
    for n in ('scarab merge, newer',):
        got.update({(c['x'], c['y']): 'call, merge' for c in mine[n]['cells'] if (c['x'], c['y']) not in got})
    for x, y, *_ in theirs:
        got.setdefault((x - 44, y + 181), 'reviewer')
    return [(x, y, by) for (x, y), by in got.items() if (x + 44, y - 181) not in NO_GAIN | AT_THE_RIM | WORSE.keys()]


def area(cells, size=(6336, 9504)):
    """The new part of the mask: 12 px round each cell, 4 px soft, less what was held back by hand before."""
    some = lambda narrow: [{'x': x, 'y': y} for x, y, _ in cells if ((x + 44, y - 181) in NARROW) == narrow]
    m = np.zeros((size[1], size[0]), np.uint8)
    for narrow, grow in ((False, 12), (True, 4)):
        if some(narrow):
            m = np.maximum(m, T.Stripes(cells=some(narrow), count=len(some(narrow)), size=size).mask(grow=grow))
    m = m.astype(np.float32) / 255
    for h in hand.HELD + [(x - 44, y + 181, *more) for x, y, *more in SPECKS]:                                         # in its own piece: the whole at once would be 1 GB
        x, y, r = h[:3]
        c = np.s_[max(y - r - 8, 0):y + r + 9, max(x - r - 8, 0):x + r + 9]
        i, j = np.mgrid[c]
        m[c] = hand.less(m[c], j, i, [h])
    return m


if __name__ == '__main__' and sys.argv[1] == 'places':
    p = places()
    PLACES.write_text(json.dumps(p))
    m, old = area(p), np.rot90(np.load(GL / 'mixed-final/mask.npy', mmap_mode='r'), 1)
    print(len(p), 'cells', {b: sum(q[2] == b for q in p) for b in {q[2] for q in p}}, '| px touched by the new part', int((m > 0).sum()), '| of them in the old mask too', int(((old > 0) & (m > 0)).sum()),
          '| near a place held by hand', [(x, y, h[:3]) for x, y, _ in p for h in hand.HELD if np.hypot(x - h[0], y - h[1]) < h[2] + 20])
if __name__ == '__main__' and sys.argv[1] == 'mix':
    k = bench.mix(MERGES['scarab merge, newer'], MERGES['scarab one exposure'], area(json.loads(PLACES.read_text())), NEW)
    print(k)
if __name__ == '__main__' and sys.argv[1] == 'finish':
    said = json.loads((GL / 'final/answers.json').read_text('utf-8'))
    S, X = bench.stack(str(NEW / 'master.tiff')), sys.modules['bench.shelf']
    try:
        r = bench.remake('green-scarab-a2', on=S, out=TIF)
    except X.Refused as e:                                      # it asks first; the words of the newer final answer the same places
        asks, words = getattr(e, 'asks', {}), said['let'] | said['take']
        print(type(e).__name__, len(asks), 'asked; asked before and not now:', sorted(words.keys() - asks.keys()), '; new:', {k: asks[k] for k in asks.keys() - words.keys()}, flush=True)
        if not asks or asks.keys() - words.keys():
            raise
        r = bench.remake('green-scarab-a2', on=S, out=TIF, **{k: {q: w for q, w in v.items() if q in asks} for k, v in said.items()})
    print('frame', r.record['frame'], 'files', r.files)
