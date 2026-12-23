W={('typ','rule'):'RTYP',('typ','unset'):'cc01f466',('dfly','unset'):'75458842',('dfly','rule'):'7604644d',('p1','unset'):'d8cc0d6c',('p1','rule'):'63b6f844'}
import sys
rtyp=sys.argv[1]
w=lambda s,a: rtyp if (s,a)==('typ','rule') else W[(s,'rule' if a=='rule' else 'unset')]
arms=['c24','unset','rule']; o=[]
def add(cell,a,case,s,cache,fold): o.append(' '.join([cell,a,case,s,cache,fold,w(s,a)]))
o.append('# device fold: three runs a cell, the arms in turn. A second render uses the cache of the first before it.')
for rep in range(3):
    order=arms[rep:]+arms[:rep]
    for s in ('typ','dfly'):
        for a in order:
            for case in ('first','second'): add(f'{s}-{rep+1}',a,case,s,f't-{s}-{a}','gpu')
o.append('# the long stack of dark skin: one first render an arm, then three later ones')
for a in arms: add('p1-0',a,'first','p1',f't-p1-{a}','gpu')
for rep in range(3):
    for a in arms[rep:]+arms[:rep]: add(f'p1-{rep+1}',a,'second','p1',f't-p1-{a}','gpu')
open('C:/strehl-scratch/impl/qf-c25/timing-1.txt','w',newline='\n').write('\n'.join(o)+'\n'); n1=sum(x[0]!='#' for x in o)
o=['# CPU fold: the close-up first and later, then the dragonfly later on a copy of the device renders\' caches. One run a cell.']
for a in ('unset','rule','c24'):
    for case in ('first','second'): add('typ-cpu',a,case,'typ',f't-typcpu-{a}','cpu')
for a in ('unset','rule','c24'): add('dfly-cpu',a,'second','dfly',f't-dflycpu-{a}<t-dfly-{a}','cpu')
open('C:/strehl-scratch/impl/qf-c25/timing-2.txt','w',newline='\n').write('\n'.join(o)+'\n')
print(n1, len(o)-1)
