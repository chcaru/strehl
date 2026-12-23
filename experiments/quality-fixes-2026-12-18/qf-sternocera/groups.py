import json,sys
C='C:/strehl-scratch/impl/rig/caps/sternocera/'
def groups(cap):
    m=json.load(open(C+cap+'/manifest.json')); n=0; out=[]
    for l in open(C+cap+'/events.jsonl'):
        e=json.loads(l)
        if e['event']=='capture_buffered':
            k=len(e['data']['response']['files']); d=e['data']
            out.append(dict(o=d['ordinal'],tier=d.get('tier'),rung=d.get('rung'),shutter=d.get('shutter'),first=n+1,n=k,focus=m['focus_positions'][d['ordinal']],group=d.get('group') or d.get('group_id'),keys=[x for x in d if x!='response'])); n+=k
    return out
if __name__=='__main__':
    for g in groups(sys.argv[1])[int(sys.argv[2]):int(sys.argv[3])]: print(g)
