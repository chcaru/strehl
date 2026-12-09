import json,sys
# per tile T and U at B3: T=C/S, U=(PM-T^2 S)/N
d=json.load(open(sys.argv[1]))
for r in d['tiles']:
  if r['kind']=='ground' if 'ground' in sys.argv else r['kind']=='ground': continue
  S=r['S']['B3'];N=r['N']['B3']
  out=[]
  for a in sys.argv[2:]:
    if a=='ground': continue
    A=r['arms'][a];T=A['C']['B3']/S;U=(A['PM']['B3']-T*T*S)/N
    out.append('%s %.3f/%.2f'%(a,T,U))
  print(r['x'],r['y'],r['a'],r['kind'],'S %.3g N %.3g'%(S,N),' '.join(out))
