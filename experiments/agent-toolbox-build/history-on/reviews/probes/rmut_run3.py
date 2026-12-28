"""rmut_run3.py: every removal of mine_env3.py by the built tests of mut-src; first without any removal. A removal that no test sees prints NOT SEEN."""
import os, pathlib, re, subprocess, sys
R = pathlib.Path(r'G:\strehl-work\tb-review-history-on'); log = (R / 'logs2/r3-mut.txt').read_text('utf-8', 'replace')
F = {'edit': ['history'], 'ui': ['history']}
for which, stem in (('edit', 'strehl_edit'), ('ui', 'strehl_ui')):
    x = pathlib.Path(re.search(r'\((\S*?' + stem + r'-\w+\.exe)\)', log)[1])
    names = subprocess.run([sys.executable, str(R / 'probes/mine_env3.py'), 'names', which], capture_output=True, text=True).stdout.split()
    for n in ['none', *names]:
        r = subprocess.run([str(x), *F[which], '--test-threads', '4'], capture_output=True, text=True, encoding='utf-8', errors='replace', env=os.environ | {'MUTANT': n}, cwd=R / 'mut-src/crates' / ('strehl-edit' if which == 'edit' else 'strehl-ui'), timeout=900)
        failed = sorted({t.split('::')[-1] for t in re.findall(r'^test (\S+) \.\.\. FAILED', r.stdout, re.M)})
        print(f'{which} {n:16}', re.findall(r'(\d+) passed; (\d+) failed', r.stdout), failed[:5] or ('NOT SEEN' if n != 'none' else 'as it is'), flush=True)
    if which == 'edit': print(*[l for l in subprocess.run([str(x), 'r3_', '--nocapture', '--test-threads', '1'], capture_output=True, text=True, encoding='utf-8', errors='replace', env=os.environ | {'MUTANT': ''}, cwd=R / 'mut-src/crates/strehl-edit').stdout.splitlines() if 'R3' in l], sep='\n', flush=True)
