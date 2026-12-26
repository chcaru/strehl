import subprocess, sys
args = ['door.py names', 'door.py loops', 'door.py size', 'made.py', 'cost.py'] if sys.argv[1:] == ['pits.py'] else sys.argv[1:]
for a in args:
    with open('G:/strehl-work/tb-review-s3/log/' + a.replace('.py', '').replace(' ', '-') + '.txt', 'w', encoding='utf8') as f:
        print(a, 'exit', subprocess.run([sys.executable, '-B', '-u', *a.split()], stdout=f, stderr=f).returncode, flush=True)
