"""Candidate 24, stage 4: tables from time24.jsonl.     python -B timetable24.py <time24.jsonl> [--trace]
One row a run: wall, the difference against the mean of the unset runs of the same stack, fold and pass, main fold and preview from the trace,
peak memory, load of other processes (median, per cent of one core), and whether the master is the proof render's."""
import json, re, sys      # noqa: E401

rows = [json.loads(x) for x in open(sys.argv[1], encoding='utf-8')]
for r in rows:
    if r['exit']:
        print('Not a result: %s, %s, exit %d after %.1f s' % (r['tag'], r['start'], r['exit'], r['wall_s']))
rows = [r for r in rows if not r['exit']]
ref = {}      # the mean of every unset run of the stack, fold and pass; an arm after an off render is held against unset second renders
for r in rows:
    if r['arm'] == 'unset':
        ref.setdefault((r['stack'], r['fold'], r['case']), []).append(r['wall_s'])
ref = {k: sum(v) / len(v) for k, v in ref.items()}
print()
print('| Cell | Arm | Pass | Wall | Against unset | Working set / private | Lowest free | Others | Render CPU | Master | Mark |')
print('| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |')
for r in rows:
    u = ref.get((r['stack'], r['fold'], 'second' if r['case'] == 'after-off' else r['case']))
    d = '' if r['arm'] == 'unset' or not u or r['case'] == 'follow' else '%+.1f s, %+.0f %%' % (r['wall_s'] - u, 100 * (r['wall_s'] / u - 1))
    print('| %s %s | %s | %s | %.1f s | %s | %.1f / %.1f GB | %.1f GB | %s %% | %s %% | %s %s | %s |' % (
        r['cell'], r['fold'], r['arm'], r['case'], r['wall_s'], d, r['peak_ws_gb'], r['peak_private_gb'], r['lowest_free_gb'], r['others_cpu_pct_of_a_core'],
        r['render_cpu_pct_of_a_core'], '`%s`' % (r['master'] or '-')[:8], {True: 'equal', False: 'NOT EQUAL', None: ''}[r['equal']],
        ' '.join(x for x in ('owner present' if r['owner_present'] else '', r['stopped']) if x)))
if '--trace' in sys.argv:
    for r in rows:
        print('\n' + r['tag'], re.search(r'cpu_load=\d+', r['probe']).group(0), r['start'])
        for x in r['trace']:
            print('   ', x[:260])
