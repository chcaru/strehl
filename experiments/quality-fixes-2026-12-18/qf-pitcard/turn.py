"""Any command under the card's ticket and slot, its output shown.   python -B mine.py turn <what it is> <command> ..."""
from common import *
with held(sys.argv[1]):
    done = subprocess.run(sys.argv[2:]).returncode
print('exit', done, flush=True)
raise SystemExit(done)
