"""How much of the lit animal is still at 0 with each rule. tables/left.txt"""
import common as K
from measure import T, inside

o = []
for s in K.SUBJ:
    lit=(K.code(K.top(s,'off'))>=K.LIT)&inside(s); r=[]
    for a in ('on','reach','broad','flat'):
        l=lit&(K.top(s,a)==0); r.append('%s %d px' % (a if a != 'on' else 'today', l.sum()))
    o.append('%-11s '%s+' ; '.join(r)); print(o[-1],flush=True)
(T / 'left.txt').write_text('lit px of the animal at 0\n' + '\n'.join(o)+'\n','utf-8',newline='\n')
