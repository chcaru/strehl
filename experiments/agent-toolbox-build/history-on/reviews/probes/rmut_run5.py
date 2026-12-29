"""rmut_run5.py: each removal of mine_env5.py by the built tests of r5-hp, without mine; first with none. h-slow waits for ever where it is seen, so that has a limit of its own."""
import os, re, subprocess, sys
Q = r'G:\strehl-work\tb-review-history-on'; x = Q + r'\probes\lib5-head.exe'; names = sys.argv[1:] or subprocess.run([sys.executable, Q + r'\probes\mine_env5.py', 'names'], capture_output=True, text=True).stdout.split()
for n in ['none', *names]:
    f = ['layers'] if n[:2] in ('n-', 'l-') else ['mend_tests', 'spare_tests', 'tests::hands', 'tests::readers', 'tests::who_', 'tests::a_reader']
    try: o = subprocess.run([x, *(f if n != 'none' else ['layers', 'mend_tests', 'spare_tests', 'tests::hands', 'tests::readers', 'tests::who_', 'tests::a_reader']), '--skip', 'r5_', '--test-threads', '4'], capture_output=True, text=True, encoding='utf-8', errors='replace', env=os.environ | {'MUTANT': n}, cwd=Q + r'\r5-hp\crates\strehl-edit', timeout=400).stdout
    except subprocess.TimeoutExpired as late: o = (late.stdout or b'').decode('utf-8', 'replace') + '\nWAITED FOR EVER'
    failed = sorted({t.split('::')[-1] for t in re.findall(r'^test (\S+) \.\.\. FAILED', o, re.M)}); print(f'{n:14}', re.findall(r'(\d+) passed; (\d+) failed', o), failed[:4] or ('waited for ever' if 'WAITED FOR EVER' in o else 'NOT SEEN' if n != 'none' else 'as it is'), flush=True)
