"""Lane frame-blur: the picture measures as a table, with the share of the loss recovered.

  python fb_pictable.py <picture.json> [...]

Recovered share, per measure X in (Dy, A): (X_arm - X_base) / (1 - X_base), where 1 is the clean reference; for Dy also
the same for the arm's matched unsharp mask, and the arm's share less the mask's (what is not sharpening).
"""
import json
import sys

for p in sys.argv[1:]:
    d = json.load(open(p))
    base = d['arms'][d['base']]
    print('== %s: reference %s, base %s, tiles %s' % (p.split('/')[-1], d['ref'], d['base'], d['tiles']))
    print('   %-26s %-4s %6s %6s %6s %6s %7s | %8s %8s %9s' % ('arm', 'band', 'Dy', 'Dx', 'A', 'N', 'A_flat', 'Dy rec', 'A rec',
                                                            'mask Dy rec'))
    for tag, v in d['arms'].items():
        if tag.endswith('/ usm') or 'B2' not in v:
            continue
        mask = d['arms'].get(tag + ' / usm', {})
        for b in ('B2', 'B3'):
            x, b0 = v[b], base[b]
            rec = lambda k: (x[k] - b0[k]) / (1 - b0[k]) if abs(1 - b0[k]) > 1e-6 else float('nan')
            mrec = (mask[b]['Dy'] - b0['Dy']) / (1 - b0['Dy']) if b in mask and abs(1 - b0['Dy']) > 1e-6 else float('nan')
            print('   %-26s %-4s %6.3f %6.3f %6.3f %6.3f %7.3f | %8.2f %8.2f %9.2f' % (
                tag, b, x['Dy'], x['Dx'], x['A'], x['N'], x['A_flat'], rec('Dy'), rec('A'), mrec))
        if 'amount' in mask:
            print('   %-26s mask amount %.3f matched N %s' % ('', mask['amount'], mask.get('matched_N')))
