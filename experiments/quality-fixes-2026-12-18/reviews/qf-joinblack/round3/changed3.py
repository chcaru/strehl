"""Clippy's and fmt's places on lines that the author's eight commits of round 3 wrote (by git blame at the head).   python -B changed3.py <repo> <log...>"""
import subprocess,sys,re
repo,*logs=sys.argv[1:]; g=lambda *a:subprocess.run(['git','-C',repo,*a],capture_output=True).stdout.decode('utf-8','replace')
C='f759490e2 b03be77ff 59f3b632e 2a70138cc b5861228d 0b3344b33 784b13a6c d89a819a0'.split(); full={g('rev-parse',c).strip() for c in C}; F={f for c in C for f in g('show','--name-only','--format=',c).split() if f.endswith('.rs')}; at={}
for f in F:
    for l in g('blame','--line-porcelain','312cc1f03','--',f).splitlines():
        m=re.match(r'([0-9a-f]{40}) \d+ (\d+)',l)
        if m and m[1] in full: at.setdefault(f,set()).add(int(m[2]))
print({k:len(v) for k,v in at.items()}); hit=0
for log in logs:
    t=open(log,encoding='utf-8',errors='replace').read()
    for m in re.finditer(r'(?:--> |Diff in )(?:\S*?src3\\|\S*?joinblack\\)?(crates\S+?\.rs):(\d+)',t):
        p=m[1].replace('\\','/')
        if any(int(m[2])+k in at.get(p,()) for k in (range(4) if 'Diff in' in m[0] else (0,))): print(log,p,m[2]); hit+=1
print('on the author\'s lines:',hit)
