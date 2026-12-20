"""The Checks count (companion_near_pin, fold samples) beside auto's count (member-1 photosites) per record.

  python -I twocounts.py <highlight-report.jsonl> [...]
"""
import json
import sys

for path in sys.argv[1:]:
    rows = []
    for line in open(path, encoding='utf-8'):
        try:
            r = json.loads(line)
        except json.JSONDecodeError:
            continue
        a = r.get('pinned_hue_auto')
        if a is None:
            continue
        rows.append((r.get('plane'), r.get('partial'), r.get('companion_near_pin'),
                     a['companion_clipped_photosites'], a['lift']))
    full = [x for x in rows if not x[1]]
    print(path, 'records', len(rows), 'main-pass (not partial)', len(full))
    checks = [x for x in full if (x[2] or 0) >= 256]
    print('  planes the Checks counts as still clipped (near_pin >= 256):', len(checks),
          ' of them not lifted by auto:', sum(1 for x in checks if not x[4]))
    print('  lifted but near_pin < 256:', sum(1 for x in full if x[4] and (x[2] or 0) < 256))
    nz = [x for x in full if (x[2] or 0) > 0 or x[3] > 0]
    ratios = [x[2] / x[3] for x in full if x[3] > 0 and x[2]]
    if ratios:
        ratios.sort()
        print('  near_pin / auto count: min %.2f median %.2f max %.2f' % (
            ratios[0], ratios[len(ratios) // 2], ratios[-1]))
    for x in nz[:12]:
        print('   plane %s near_pin %s auto %s lift %s' % (x[0], x[2], x[3], x[4]))
