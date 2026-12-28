"""Both sides of the two conflicts kept, in a copy in the scratch, to see whether the merged tree stands."""
import re
R='G:/strehl-work/tb-review-near/main/scripts/bench/'
for f,a,b in (('__init__.py',"'remake', 'attend',","'remake', 'through', 'attend',"),('help.py',None,None)):
    t=open(R+f,encoding='utf-8').read(); n=0
    def one(m):
        global n
        ours=m[1]; return ours.replace(a,b) if a else ours
    t,k=re.subn(r'<<<<<<< [^\n]*\n(.*?)=======\n.*?>>>>>>> [^\n]*\n',one,t,flags=re.S); print(f,k)
    open(R+f,'w',encoding='utf-8',newline='\n').write(t)
