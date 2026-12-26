"""third.py: no program of Strehl, no card. (1) The box ends what a study started, also a grandchild whose parent has gone.
First unpack `scripts` of 87b20428a into at-head3 beside this file. (2) Can the guard's count see a new user of the box? (3) A record that names one merge, then another."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import importlib, pathlib, re, subprocess, tempfile, time, tomllib, types
import psutil
sys.path.insert(0, 'G:/strehl-work/tb-review-s3/at-head3/scripts')
from bench import pace
D = importlib.import_module('bench.develop'); T = pathlib.Path(tempfile.mkdtemp(dir='G:/strehl-work/tb-review-s3'))
note = T / 'ids.txt'
leaf = f"import os,time; open(r'{note}','a').write(str(os.getpid())+chr(10)); time.sleep(60)"
mid = f"import subprocess,sys; subprocess.Popen([sys.executable,'-c',{leaf!r}],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)"
for how in ('stopped', 'ended by itself') * 5:
    note.unlink(missing_ok=True)
    top = f"import subprocess,sys,time; subprocess.run([sys.executable,'-c',{mid!r}]); time.sleep({30 if how == 'stopped' else 1.5})"
    try:
        with pace.Started([sys.executable, '-c', top], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL) as p:
            until = time.time() + 20
            while not (note.is_file() and note.read_text().endswith('\n')) and time.time() < until: time.sleep(.1)
            left = int(note.read_text()); lived = psutil.pid_exists(left)
            if how == 'stopped': raise KeyboardInterrupt
            p.communicate()
    except KeyboardInterrupt: pass
    at_once = psutil.pid_exists(left); began = time.time()
    while psutil.pid_exists(left) and time.time() - began < 5: time.sleep(.01)
    print(how, '| a grandchild lived:', lived, '| its number is known at once after:', at_once, '| still after', round(time.time() - began, 2), 's:', psutil.pid_exists(left), '| exit', p.returncode)
count = lambda text: len(re.findall(r'subprocess\.(?:run|Popen|call|check_\w+)\(', text))
s = pathlib.Path('at-head3/scripts/bench/look.py').read_text('utf-8')
print('guard counts in look.py:', count(s), '| with a new pace.Started(...) in it:', count(s + "\nwith pace.Started(['x']) as p: pass\n"), '| with a new subprocess.Popen:', count(s + "\nsubprocess.Popen(['x'])\n"))
f = T / 'x.tiff'; f.write_bytes(b'x')
for m in (['a merge by a rule, bounds 111', 'not timed', 'not cleared'], ['a merge handed in', 'not timed', 'not cleared']):
    D._say_handed(f, types.SimpleNamespace(marks=m)); print(tomllib.loads(D._record(f).read_text())['handed'])
import shutil; shutil.rmtree(T)
