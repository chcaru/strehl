import json,sys
a,b=[[json.loads(l) for l in open(f)] for f in sys.argv[1:3]]
def st(r): n,q,right,(how,_,calls)=r; nothing=how in('nothing','outside'); return how,[c[1] for c in calls[:3]],(bool(set(right)&{c[1] for c in calls[:3]}) and not nothing) if right else nothing
d=[(x[1],st(x),st(y)) for x,y in zip(a,b) if st(x)!=st(y)]
print(len(a),'questions; answered well: main',sum(st(x)[2] for x in a),'head',sum(st(x)[2] for x in b),'; differ',len(d)); [print(*x) for x in d]
