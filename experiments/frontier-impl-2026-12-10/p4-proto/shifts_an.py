"""Lane p4-proto: why the exact arm's planes need larger registration shifts than the nominal arm's.

  python shifts_an.py <pairs.json> [<out.json>]

Claim tested: the nominal assembly of a group is a picture at member 1's frame moved by the members' mean
residual rbar = mean_k (d_k - SEQ_k) (member 1's residual is 0), while the exact assembly is at member 1's
frame. Then shift_a(i, j) - shift_c(i, j) = s * (rbar_i - rbar_j) with s = +1 or -1 by the registration's sign
convention, and the pairs whose exact-arm shift passes the score's 1 px limit are the ones the score refused.
"""
import json
import sys

import numpy as np

from common_p4 import ea


def main():
    res = json.load(open(sys.argv[1]))
    pos = ea.load_positions()
    rbar = np.array([(p - ea.SEQ).mean(0) for p in pos])           # (30, 2) photosites
    out = {}
    for colour in ('green', 'red'):
        A = {(r['i'], r['j']): r for r in res['arms']['a-' + colour]}
        C = {(r['i'], r['j']): r for r in res['arms']['c-' + colour]}
        X, Y, rows = [], [], []
        for ij, ra in A.items():
            rc = C[ij]
            for ta, tc in zip(ra['tiles'], rc['tiles']):
                X.append(rbar[ij[0]] - rbar[ij[1]])
                Y.append(np.array(ta['shift']) - np.array(tc['shift']))
                rows.append((ij, ta['t'], ta['shift'], tc['shift'], ta['accepted'], tc['accepted']))
        X, Y = np.array(X), np.array(Y)
        fit = {}
        for ax, nm in ((0, 'y'), (1, 'x')):
            s = float((X[:, ax] * Y[:, ax]).sum() / (X[:, ax] ** 2).sum())
            r = Y[:, ax] - s * X[:, ax]
            fit[nm] = {'slope': s, 'residual_rms_px': float(np.sqrt((r ** 2).mean())), 'shift_difference_rms_px': float(np.sqrt((Y[:, ax] ** 2).mean()))}
        shc = np.array([r[3] for r in rows])
        sha = np.array([r[2] for r in rows])
        refused_c = [r for r in rows if not r[5]]
        refused_a = [r for r in rows if not r[4]]
        out[colour] = {
            'fit_shift_a_minus_c_on_rbar_difference': fit,
            'exact_arm_abs_shift_px': {'median': float(np.median(np.abs(shc).max(1))), 'max': float(np.abs(shc).max())},
            'nominal_arm_abs_shift_px': {'median': float(np.median(np.abs(sha).max(1))), 'max': float(np.abs(sha).max())},
            'tiles_refused_exact': len(refused_c), 'tiles_refused_nominal': len(refused_a),
            'refused_exact_shift_range_px': [float(np.abs(np.array([r[3] for r in refused_c])).max(1).min()) if refused_c else None,
                                             float(np.abs(np.array([r[3] for r in refused_c])).max()) if refused_c else None],
            'pairs_with_a_refused_tile_exact': sorted({r[0] for r in refused_c}),
        }
        print('==', colour)
        for nm in ('y', 'x'):
            print('  shift_a - shift_c against rbar_i - rbar_j, %s: slope %.3f, residual rms %.3f px (difference rms %.3f px)' % (
                nm, fit[nm]['slope'], fit[nm]['residual_rms_px'], fit[nm]['shift_difference_rms_px']))
        print('  largest |shift| per tile: exact median %.2f max %.2f px; nominal median %.2f max %.2f px' % (
            out[colour]['exact_arm_abs_shift_px']['median'], out[colour]['exact_arm_abs_shift_px']['max'],
            out[colour]['nominal_arm_abs_shift_px']['median'], out[colour]['nominal_arm_abs_shift_px']['max']))
        print('  tiles refused by the 1 px limit: exact %d, nominal %d; refused exact shifts span %s px' % (
            len(refused_c), len(refused_a), out[colour]['refused_exact_shift_range_px']))
        print('  pairs with a refused tile (exact):', len(out[colour]['pairs_with_a_refused_tile_exact']))
    out['rbar_per_group'] = rbar.tolist()
    if len(sys.argv) > 2:
        json.dump(out, open(sys.argv[2], 'w'), indent=1)


if __name__ == '__main__':
    main()
