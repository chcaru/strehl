import json,re
k=json.load(open('work/blind3-key-today.json')); t={}
for l in open('work/blind3-answers.txt'):
    n,r=l.strip().split(' ',1); e=k[n]; g=e['guard']; m=re.match(r'([AB]) better',r); v='alike' if not m else ('guard better' if m[1]==g else 'GUARD WORSE'); f=re.search(r'([AB]) FAULT',r); fs='' if not f else ('FAULT in guard' if f[1]==g else 'fault in layer')
    d=t.setdefault(e['window'],{}); d[v]=d.get(v,0)+1
    if fs: d[fs]=d.get(fs,0)+1
    if v!='alike': print(n,e['window'],e['x'],e['y'],e['shots'],v,fs,'|',r)
print(t)
