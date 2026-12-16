"""Lane relief, round 2: the export cells' table (timing3.py's timing.json): per photograph, export and arm, the
three process wall times and their median, then the median peak private and working set (GB).

  python exportsum.py timing.json
"""
import json
import statistics as st
import sys

rows = json.loads(open(sys.argv[1], encoding='utf-8').read())['rows']
cells = {}
for r in rows:
    cells.setdefault((r['photo'], r['export']), {}).setdefault(r['arm'], []).append(r)
for (photo, export), arms in cells.items():
    line = [f'{photo} {export}']
    med = {}
    for arm in ('B', 'N0', 'N1'):
        rs = arms.get(arm, [])
        walls = [x['process_wall_s'] for x in rs]
        med[arm] = (st.median(walls), st.median(x['peak_private_gb'] for x in rs),
                    st.median(x['peak_working_set_gb'] for x in rs))
        line.append(f"{arm}: {' '.join(f'{w:.2f}' for w in walls)} ({med[arm][0]:.2f}); "
                    f"{med[arm][1]:.2f} / {med[arm][2]:.2f}")
    line.append(f"N1-N0 {med['N1'][0] - med['N0'][0]:+.2f} s {med['N1'][1] - med['N0'][1]:+.2f} GB; "
                f"A/A B spread {max(x['process_wall_s'] for x in arms['B']) - min(x['process_wall_s'] for x in arms['B']):.2f} s")
    print(' | '.join(line))
