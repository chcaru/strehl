"""Review of lane restore-gear: three estimators of the green cutoff per stack, and where the fit grid binds.

  python estimators.py <probe dir> > estimators.txt

Per stack (today's arm, every usable tile, pooled by power as the engine): the joint fit, green's own fit (grid
0.400-0.900: a value within two steps of 0.400 is marked FLOOR), red's own fit, and the model-free cube-root zero
anchored at green's own fit as the engine prints it (`cube_root_cutoff(signal, fc)`, optical-restore.rs:533).
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from blend import cube_root_cutoff, pooled  # noqa: E402
from tiles import fit_cutoff, fits, load  # noqa: E402

FAM = [('F1 near 56 360', ['prod-A', 'b1-A', 'b5-A', 'b6-A', 'g-A', 'b2-A', 'b3-A', 'b4-A', 'b7-A', 'b5-C', 'b6-C',
                           'b7-C']),
       ('F2 near 59 800', ['held-A', 'furn-A', 'dn1-A', 'dn2-A', 'dn3-A', 'dn4-A']),
       ('other subjects', ['bf-A'])]


def main():
    for fam, names in FAM:
        print('==', fam)
        print('%-7s %4s %7s %7s %6s %7s %9s' % ('stack', 'n', 'joint', 'G own', '', 'R own', 'cube-root'))
        for n in names:
            v = load(n)
            if v is None or not v['tiles']:
                continue
            (jg, _), own = fits(v['tiles'])
            so, sr, nr = pooled(v['tiles'])
            g = fit_cutoff(sr)[0]
            cr = cube_root_cutoff(sr, g)
            print('%-7s %4d %7.3f %7.3f %6s %7.3f %9s' % (n, len(v['tiles']), jg, own[1],
                                                         'FLOOR' if own[1] <= 0.4081 else '', own[0],
                                                         '%.3f' % cr if cr else '-'))


if __name__ == '__main__':
    main()
