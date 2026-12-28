import json,re
j=json.load(open('G:/strehl-work/tb3-window/store3/0d51e8906c6fe35784abf9c0/finish.json'))
def show(v,p='',d=0):
    if isinstance(v,dict):
        for k,x in v.items(): show(x,p+'/'+k)
    elif isinstance(v,list): print(p,'list',len(v),str(v[:6])[:120] if not any(isinstance(x,str) for x in v) else '')
    elif isinstance(v,str): print(p,'str',len(v), v if not re.search(r'[\\/]',v) and len(v)<60 else '(hidden)')
    else: print(p,v)
show(j)
