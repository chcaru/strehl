"""rmut_run2.py edit|ui names...: each removal by the built tests of mut-src."""
import os, pathlib, re, subprocess, sys
R = pathlib.Path(r'G:\strehl-work\tb-review-history-on'); log = (R / 'logs2/mut-tests.txt').read_text('utf-8', 'replace'); which = sys.argv[1]
x = pathlib.Path(re.search(r'\((\S*?' + ('strehl_edit' if which == 'edit' else 'strehl_ui') + r'-\w+\.exe)\)', log)[1])
F = os.environ.get('F', '').split() or (['history', 'relief', 'neighbourhood', 'recipe'] if which == 'edit' else ['edit_history', 'relief', 'photo_history', 'recovery', 'jobs', 'develop'])
for n in sys.argv[2:]:
    try: r = subprocess.run([str(x), *F, '--test-threads', '4'], capture_output=True, text=True, encoding='utf-8', errors='replace', env=os.environ | {'MUTANT': n}, cwd=R / 'mut-src/crates' / ('strehl-edit' if which == 'edit' else 'strehl-ui'), timeout=900)
    except subprocess.TimeoutExpired: print(f'{which} {n:18} TIMEOUT', flush=True); continue
    print(f'{which} {n:18}', re.findall(r'(\d+) passed; (\d+) failed', r.stdout), sorted({t.split('::')[-1] for t in re.findall(r'^test (\S+) \.\.\. FAILED', r.stdout, re.M)})[:4] or 'NOT SEEN', flush=True)
