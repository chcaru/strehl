"""Run several of these scripts one after the other inside one lock hold: chain.py a.py args ++ b.py args. Stops at a failure."""
import subprocess
import sys

part = []
for word in sys.argv[1:] + ['++']:
    if word != '++':
        part.append(word)
        continue
    print('=== ' + ' '.join(part), flush=True)
    code = subprocess.run([sys.executable, '-I', *part]).returncode
    if code:
        sys.exit(code)
    part = []
