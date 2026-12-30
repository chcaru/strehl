"""Is the haze rule the cause? Two folds of one kept window, the clean beetle's, by one program with every other switch alike: the rule on, and the rule off. They were made by lane
qf-mends2 for its line 0 and are read here, not made. Nothing is folded.

Run: python -B pair.py <beetle.npz> <beetle-older.npz> <folder of the clean window> <the fold with the rule> <the fold without>
A cell is asked where green has 16 and more, its sharp shot is in place and is the same shot in both windows, and it lies a cell or more inside what was folded (the window less 256 px at each edge).
FIXED BEFORE THE RUN. L = the share of these cells that lose .33 L* or more in the chosen picture's curve, at every light (lead.py). A is L of the older window less L of the clean one; B is L
without the rule less L with it. The rule is the cause if B is .8 of A or more; it is not if B is under .5 of A; between, it is a part. The fold with the rule must give the clean window's own L
within .1 of a point, or nothing is told. The green that is kept is told by the bins of `t` for all four merges."""
import pathlib
import pickle
import sys

sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard
memguard.limit(2.5)
import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[2] / 'scripts')]
import lead
import measure as m

OFF = 256


def main(clean, older, folder, with_rule, without):
    from bench import Window
    a, b = lead.faint(clean), lead.faint(older)
    alike = a['asked'] & b['asked'] & (a['sharp'] == b['sharp']) & (a['place'] == 0) & (b['place'] == 0)      # struck sites were mended otherwise in the older window: its shots part a little
    whole = np.asarray(Window(folder).wide.whole, np.float32)
    with np.load(pathlib.Path(clean).with_suffix('.drawing.npz')) as z:
        ref, noise, unit = z['ref'][..., 1].astype(np.float32), tuple(float(v) for v in z['noise']), float(z['plain'][1])

    def kept(light):
        return m.cells(m.fine(m.steady(np.ascontiguousarray(light[..., 1]), *noise)) * ref) / unit / a['have']

    def folded(file):
        its = np.asarray(pickle.loads(pathlib.Path(file).read_bytes())['light'], np.float32)
        assert its.shape == tuple(n - 2 * OFF for n in whole.shape[:2]) + (3,), its.shape
        out = whole.copy()
        out[OFF:-OFF, OFF:-OFF] = its
        return kept(out)

    off = float(np.nanmax(np.abs(kept(whole) - a['kept'])[a['asked']]))
    print(f'the measure, asked of the clean window\'s own merge again, parts from the saved count by {off:.3g} at most')
    inner = np.zeros(a['best'].shape, bool)
    c = OFF // m.CELL + 1
    inner[c:-c, c:-c] = True
    all_of = {'older window': b['kept'], 'fold without the rule': folded(without), 'fold with the rule': folded(with_rule), 'clean window': a['kept']}
    share = {}
    for name, k in all_of.items():
        own = b if name == 'older window' else a                    # each merge against the shots of its own window
        gone = (1 - k) * np.sqrt(np.maximum(own['best'], 0)) * lead.BAND * np.sqrt(lead.DARK + lead.SLOPE * own['light'])
        lost = lead.chosen(own['light'], gone)
        here = alike & inner
        strong = here & (a['best'] >= 16) & (b['best'] >= 16)
        share[name] = float((lost[strong] >= lead.SEEN_L).mean())
        told = [float((k * own['have'])[p].sum() / own['have'][p].sum()) for low, high in (*lead.FAINT, (16, np.inf)) for p in [here & (a['best'] >= low) & (a['best'] < high)]]
        print(f'   {name:24} strong green {strong.sum()} cells, lose {lead.SEEN_L} L* or more: {share[name]:.2%}; green kept at 4 to 8, 8 to 16, 16 and more: {np.round(told, 3).tolist()}')
    A, B = share['older window'] - share['clean window'], share['fold without the rule'] - share['fold with the rule']
    same = abs(share['fold with the rule'] - share['clean window']) <= .001
    print(f'A, between the windows: {A:.2%}; B, the rule alone: {B:.2%}, {B / A:.2f} of A:',
          'NOTHING IS TOLD, the fold with the rule is not the clean window' if not same else 'THE RULE IS THE CAUSE' if B >= .8 * A else 'the rule is NOT the cause' if B < .5 * A else 'the rule is a part of it')


if __name__ == '__main__':
    main(*sys.argv[1:])
