"""Two older tests of the window, twenty times each by themselves, on the merged tree and on main, in turns."""
import re, subprocess, pathlib, os
R = pathlib.Path(r'G:\strehl-work\tb-review-history-on')
def exe(log): return re.search(r'\((\S*?strehl_ui-\w+\.exe)\)', (R / 'logs2' / log).read_text('utf-8', 'replace'))[1]
X = {'merged': (exe('head-tests.txt'), R / 'head-src/crates/strehl-ui'), 'main': (exe('main-tests.txt'), R / 'main-src/crates/strehl-ui')}; C = {}
for i in range(20):
    for t in ('a_look_is_answered_while_an_export_waits', 'hole_a_folder_away_for_a_moment_is_taken_as_none', 'a_pan_shows_prefetched_tiles_at_once_and_develops_only_new_ones'):
        for k, (x, d) in X.items():
            r = subprocess.run([x, t, '--test-threads', '1'], capture_output=True, text=True, encoding='utf-8', errors='replace', cwd=d); ok = '1 passed; 0 failed' in r.stdout; C.setdefault((t, k), []).append(ok)
            if not ok: print(i, k, t, (re.findall(r'panicked at .*?\n.*', r.stdout) or [r.stdout[-200:]])[0][:250], flush=True)
    if i % 5 == 4: print({f'{t[:30]} {k}': f'{sum(v)} of {len(v)}' for (t, k), v in C.items()}, flush=True)
