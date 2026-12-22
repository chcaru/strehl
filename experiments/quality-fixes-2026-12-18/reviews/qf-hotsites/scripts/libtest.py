import re, subprocess, sys, pathlib
which = sys.argv[1]
cwd = {'fix': 'C:/strehl-scratch/impl/qf-review-hotsites/src970/crates/strehl-cli', 'base': 'C:/strehl-scratch/impl/wt/qf-review-hotsites/crates/strehl-cli'}[which]
exe = 'C:/strehl-scratch/impl/qf-review-hotsites/bin/' + {'fix': 'fix/libtest-fix.exe', 'base': 'mine/libtest-base.exe'}[which]
print(which, exe, flush=True)
p = subprocess.run([exe, '--test-threads', '8'], cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace')
pathlib.Path('C:/strehl-scratch/impl/qf-review-hotsites/work/libtest-%s.txt' % which).write_text(p.stdout, encoding='utf-8')
print('\n'.join(sorted(set(re.findall(r'^test (\S+) \.\.\. FAILED', p.stdout, re.M)))))
print(re.findall(r'^test result.*', p.stdout, re.M), 'exit', p.returncode)
