"""The sets without a program, one after another, in the tree that is named."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import os, re, subprocess
root = sys.argv[1]
for n in ('BENCH_PROGRAM', 'BENCH_HISTORY', 'BENCH_SHELF', 'BENCH_HOME', 'BENCH_KEPT', 'BENCH_ASKED_LOG'): os.environ.pop(n, None)
r = subprocess.run([sys.executable, '-B', 'scripts/bench'], cwd=root, capture_output=True, text=True, encoding='utf-8'); s = r.stdout.splitlines()
print(f'the first screen: {len(s)} lines, the longest {max(map(len, s))}', flush=True)
for t in sys.argv[2:]:
    r = subprocess.run([sys.executable, '-B', f'scripts/{t}.py'], cwd=root, capture_output=True, text=True, encoding='utf-8')
    by = sorted({l[:150] for l in r.stderr.splitlines() if l.startswith(('FAIL: ', 'ERROR: '))})
    print(t, 'exit', r.returncode, re.findall(r'(?m)^(?:Ran|OK|FAILED).*', r.stderr), by, re.findall(r'(?m)^\S*Error: .{0,300}', r.stderr)[:5], flush=True)
