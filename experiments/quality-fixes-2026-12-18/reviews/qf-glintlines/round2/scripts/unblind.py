import json, collections, sys
G='G:/strehl-work/qf-review-glintlines/r2/'; K=json.load(open(G+(sys.argv[1] if len(sys.argv)>1 else 'keyA.json'))); T=collections.OrderedDict(); L=[]
for l in open(G+(sys.argv[2] if len(sys.argv)>2 else 'answers.txt')):
    p=l.split(None,6); i,near,*v=p[:6]; af,al,bf,bl=map(int,v); k=K[i]; w='A' if k['A']=='r2' else 'B'; other=k['B' if w=='A' else 'A']; f={'A':(af,al),'B':(bf,bl)}; o='AB'[w=='A']; a,b=f[w],f[o]
    n='same' if near=='same' else 'r2' if near==w else other
    d=T.setdefault((k['deck'],k['window']),collections.Counter()); d['rows']+=1; d['nearer '+n]+=1; ret=a[0]>=2 and a[0]>b[0]; d['RETURNED']+=ret; d['faint returned']+=a[0]==1 and b[0]==0; d['fault cured']+=b[0]>a[0]; d['real kept']+=b[1]>a[1]; d['real lost']+=a[1]>b[1]
    L.append((k['deck'],k['window'],i,k['x'],k['y'],'nearer',n,f'r2 fault {a[0]} lost {a[1]} | {other} fault {b[0]} lost {b[1]}','RETURNED' if ret else '','r2 is '+w,p[6].strip() if len(p)>6 else ''))
for r in sorted(L,key=lambda r:(r[0],r[1],int(r[2]))):
    if r[6]!='same' or 'RET' in r[8] or r[10]: print(*r)
for k in sorted(T): print(*k,dict(sorted(T[k].items())))
