"""Print the D5 measurement table from measure.py's JSON files (lane finish-export).

  python table.py meas-scarab.json meas-bfly8.json meas-s650.json
"""
import json
import sys

print('| Picture | Copy | Mean against full, today / new | Glint peak median, full / today / new | '
      'Over display 0.8, full / today / new | Ground band px above 0, today / new (of n) |')
print('| --- | --- | --- | --- | --- | --- |')
for path in sys.argv[1:]:
    r = json.load(open(path))
    name = path.split('meas-')[-1].split('.json')[0]
    full = r['full']
    for copy in ('s2546', 's2546-sh', 's1188', 's2376', 'h2546', 'h1188'):
        row = r.get(copy)
        if not row or 'today' not in row:
            continue
        t, n = row['today'], row['new']
        hdr = copy.startswith('h')
        unit = ' nits' if hdr else ''
        fmt = '%.0f' if hdr else '%.3f'
        over = '-' if hdr else '%.2f / %.2f / %.2f %%' % (100 * full['sdr_share_over_0.8'], 100 * t['share_over_0.8'],
                                                           100 * n['share_over_0.8'])
        band = '-'
        if 'band_pixels' in t:
            band = '%d / %d (%d)' % (t['band_above_zero'], n['band_above_zero'], t['band_pixels'])
        print('| %s | %s | %.3f / %.3f | %s / %s / %s%s | %s | %s |' % (
            name, copy, t['mean_vs_full'], n['mean_vs_full'], fmt % t['glint_full_median'],
            fmt % t['glint_median'], fmt % n['glint_median'], unit, over, band))
