import json,sys
n=sys.argv[1]; k=json.load(open('pic/key-%s.json'%n)); r={l.split()[0]:[int(v) for v in l.split()[1:]] for l in open('pic/score-%s.txt'%n)}
t={}
for i,(x,y,a,c) in enumerate(k):
    t.setdefault((c,a),[0,0,0]); q=t[c,a]; q[2]+=1; q[0]+=i in r['S']; q[1]+=i in r['s']
for q in sorted(t): print(n,q,'clear',t[q][0],'soft',t[q][1],'of',t[q][2])
print('ring, called square:',[(i,k[i][:2]) for i in r['S']+r['s'] if k[i][2]=='ring'])
