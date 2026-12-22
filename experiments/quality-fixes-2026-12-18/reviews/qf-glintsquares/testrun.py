"""One test program under the lock with a ticket: python testrun.py LOG EXE [args]"""
import subprocess, sys, os
sys.argv, a = [sys.argv[0], 'empty.txt'], sys.argv
open('empty.txt', 'w').close()
from run import acquire, release, note
t = acquire('tests')
try:
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith('STREHL_')}
    env.update(LOCALAPPDATA='C:\\strehl-scratch\\impl\\qf-review-glintsquares\\local', STREHL_CACHE_DIR='C:\\strehl-scratch\\impl\\qf-review-glintsquares\\work\\test-cache')
    with open(a[1], 'w') as f:
        r = subprocess.run(a[2:], cwd='C:/strehl-scratch/impl/wt/qf-review-glintsquares-src/crates/strehl-cli', env=env, stdout=f, stderr=subprocess.STDOUT, timeout=890)
finally:
    release(t)
note('tests %s exit %d' % (a[1], r.returncode))
