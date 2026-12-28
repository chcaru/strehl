"""rmut_run4.py: each removal of mine_env4.py by the built tests of mut-src, those of the history alone and not the reader's own; first with none."""
import os, re, subprocess, sys, time
x = r'G:\strehl-work\tb-review-history-on\probes\lib-mut.exe'; names = sys.argv[1:] or subprocess.run([sys.executable, r'G:\strehl-work\tb-review-history-on\probes\mine_env4.py', 'names'], capture_output=True, text=True).stdout.split()
def run(n, *f): return subprocess.run([x, *f], capture_output=True, text=True, encoding='utf-8', errors='replace', env=os.environ | {'MUTANT': n}, cwd=r'G:\strehl-work\tb-review-history-on\mut-src\crates\strehl-edit', timeout=900).stdout
for n in ['none', *names]:
    o = run(n, 'mend_tests', 'spare_tests', 'layer_tests', '--skip', 'r4_', '--skip', 'again_', '--skip', 'two_hands', '--skip', 'the_report_grows', '--test-threads', '4'); failed = sorted({t.split('::')[-1] for t in re.findall(r'^test (\S+) \.\.\. FAILED', o, re.M)})
    print(f'{n:18}', re.findall(r'(\d+) passed; (\d+) failed', o), failed[:4] or ('NOT SEEN' if n != 'none' else 'as it is'), flush=True)
