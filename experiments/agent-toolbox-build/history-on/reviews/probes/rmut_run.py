"""The removals of mine_env.py, each by the built tests. rmut_run.py edit|ui"""
import os, pathlib, re, subprocess, sys
R = pathlib.Path(r'G:\strehl-work\tb-review-history-on'); log = (R / 'logs/mut-tests.txt').read_text('utf-8', 'replace')
exe = lambda k: R / 'mut-src' / re.search(rf'Executable unittests \S*src.(?:lib|main)\.rs \((.*?{k}-\w+\.exe)\)', log)[1]
which = sys.argv[1]; x = exe('strehl_edit' if which == 'edit' else 'strehl_ui')
F = ['history', 'relief', 'neighbourhood', 'library', 'recipe'] if which == 'edit' else ['edit_history', 'relief', 'photo_history', 'recovery', 'history', 'jobs']
names = subprocess.run([sys.executable, '-B', str(R / 'probes/mine_env.py'), 'names', which], capture_output=True, text=True).stdout.split()
F = os.environ.get('F', '').split() or F
for n in sys.argv[2:] or ['none', *names]:
    try: r = subprocess.run([str(x), *F, '--test-threads', '4'], capture_output=True, text=True, encoding='utf-8', errors='replace', env=os.environ | {'MUTANT': n}, cwd=R / 'mut-src/crates' / ('strehl-edit' if which == 'edit' else 'strehl-ui'), timeout=400)
    except subprocess.TimeoutExpired: print(f'{n:18} TIMEOUT', flush=True); continue
    print(f'{n:18}', re.findall(r'test result: (.*?);', r.stdout), re.findall(r'(\d+) passed; (\d+) failed', r.stdout), sorted(set(re.findall(r'^test (\S+) \.\.\. FAILED', r.stdout, re.M)))[:4], flush=True)
