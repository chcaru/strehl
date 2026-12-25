"""s2's four folds of the scarab's window against each other. Lights are read as maps."""
import numpy as np, pathlib; F = pathlib.Path('G:/strehl-work/qf-review-pitfit/folds'); L = {n: np.memmap(F / f's2-{n}/light-processor.f32', '<f4', 'r') for n in ('unset', 'pits', 'neutral', 'noise')}
for a, b in (('unset', 'pits'), ('unset', 'neutral'), ('pits', 'noise')): d = np.abs(np.asarray(L[a]) - np.asarray(L[b])); print(a, b, 'farthest %.3f DN; over 1 DN at %.3f %%' % (d.max(), 100 * (d > 1).mean()))
