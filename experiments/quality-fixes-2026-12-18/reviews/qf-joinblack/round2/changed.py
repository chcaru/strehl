"""Clippy's places that lie on lines the author's branch changed. python -B changed.py <repo> <log...>"""
import subprocess,sys,re
repo=sys.argv[1]; d=subprocess.run(['git','-C',repo,'diff','-U0','b24754065...c1ec82a56','--','crates'],capture_output=True).stdout.decode('utf-8','replace'); at={}; f=None
for l in d.splitlines():
    if l.startswith('+++ b/'): f=l[6:]
    m=re.match(r'@@ -\S+ \+(\d+)(?:,(\d+))? @@',l)
    if m: a,n=int(m[1]),int(m[2] or 1); at.setdefault(f,set()).update(range(a,a+n))
print({k:len(v) for k,v in at.items()}); hit=0
for log in sys.argv[2:]:
    for m in re.finditer(r'--> (?:.*?src2\\)?(crates\S+?):(\d+):\d+',open(log,encoding='utf-8',errors='replace').read()):
        p=m[1].replace('\\','/')
        if int(m[2]) in at.get(p,()): print(log,p,m[2]); hit+=1
print('on changed lines:',hit)
