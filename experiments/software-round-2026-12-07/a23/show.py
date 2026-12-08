import json, sys
r = json.load(open(sys.argv[1]))
for k, e in r.items():
    if k == 'settings': continue
    print(k, 'groups', e['groups'], 'plant', e.get('plant_recovery'), 'Rtrace', e.get('R_trace_rms_over_glint_rows_px_median'))
    for kind in ('within_random', 'within_blocked', 'within_plant_blocked'):
        for sel, row in e[kind].items():
            print(' ', kind, sel, 'pairs', row['pairs'], 'glints', row['glints'], ' '.join('%s:%+.4f[%+.4f,%+.4f]' % (a, row[a]['removed_px'], *row[a]['gain_ci95']) for a in ['A','L','R','C','P','Q','RQ','CQ','RC']), 'T rms %.3f/%.3f' % (row['T']['rms_y'], row['T']['rms_x']))
    print('  A24', e['A24_base_vs_member1']); print('  ladder', e['ladder_shorter_vs_longer_member1'])


