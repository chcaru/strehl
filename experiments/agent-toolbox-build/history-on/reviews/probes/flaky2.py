"""The same tests on a pressed PC: six at once, three of each tree, seven rounds."""
import re, subprocess, pathlib, sys
exec(open(r'G:\strehl-work\tb-review-history-on\probes\flaky.py', encoding='utf-8').read().split('for i in range(20):')[0])
for i in range(7):
    for t in ('a_look_is_answered_while_an_export_waits', 'hole_a_folder_away_for_a_moment_is_taken_as_none', 'a_pan_shows_prefetched_tiles_at_once_and_develops_only_new_ones'):
        P = [(k, subprocess.Popen([x, t, '--test-threads', '1'], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace', cwd=d)) for _ in range(3) for k, (x, d) in X.items()]
        for k, p in P:
            o = p.communicate()[0]; ok = '1 passed; 0 failed' in o; C.setdefault((t, k), []).append(ok)
            if not ok: print(i, k, t[:30], ' '.join((re.findall(r'panicked at .*?\n.*', o) or [o[-200:]])[0].split())[:260], flush=True)
print({f'{t[:30]} {k}': f'{sum(v)} of {len(v)}' for (t, k), v in C.items()}, flush=True)
