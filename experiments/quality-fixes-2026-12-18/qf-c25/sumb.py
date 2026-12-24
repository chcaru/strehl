"""The question of the later renders: timing-b/time25.jsonl, by stack and program."""
import json, statistics as st      # noqa: E401
R = [r for r in map(json.loads, open('C:/strehl-scratch/impl/qf-c25/timing-b/time25.jsonl', encoding='utf-8'))]
for i, r in enumerate(R): print(i + 1, r['start'][11:], r['tag'], 'wall', r['wall_s'], 'user', r['user_s'], 'kernel', r['kernel_s'], 'faults M', round(r['page_faults'] / 1e6, 2), 'read', r['read_mb'], 'write', r['write_mb'], 'ws', r['peak_ws_gb'], 'clock', r['clock_pct_of_base'], 'others', r['others_cpu_pct_of_a_core'], r['probe'], 'DISTURBED' if r['disturbed'] else '', r['equal'], r['exe_sha'])
S = lambda v: '%.2f (%.2f to %.2f)' % (st.median(v), min(v), max(v))      # noqa: E731
for s in ('typ', 'dfly', 'p1'):
    for a in dict.fromkeys(r['arm'] for r in R):
        v = [r for r in R if r['stack'] == s and r['arm'] == a and not r['disturbed']]
        if v: print(s, a, len(v), 'wall', S([r['wall_s'] for r in v]), 'user', S([r['user_s'] for r in v]), 'kernel', S([r['kernel_s'] for r in v]))
