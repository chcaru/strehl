"""Recipes with their regions and key areas' files, as Develop saves them.   python newrec.py"""
import json
W,H=1188,792
BLACK={'jav':[(880,680),(915,692),(940,722),(985,752),(1010,768),(1010,788),(880,788)],
 'dfly':[(200,590),(205,640),(230,690),(290,742),(340,756),(420,756),(420,790),(230,782),(150,620)]}
def region(i,name,shape,feather=.4):
    return dict(id=i,name=name,shape=shape,feather=feather,enabled=True,adjustments={})
def put(case,base,areas,relief=0):
    r=json.load(open('rec/%s.json'%base)); r['regions']=[]; ks=[]
    for i,(name,shape,choice) in enumerate(areas):
        r['regions'].append(region('region-%d'%(i+1),name,shape)); ks.append(dict(region='region-%d'%(i+1),choice=choice))
    json.dump(r,open('rec/new/%s.strehl-edits.json'%case,'w'),indent=1)
    if relief: json.dump(dict(format=1,relief=relief),open('rec/new/%s.strehl-relief.json'%case,'w'))
    if ks: json.dump(dict(format=1,areas=ks),open('rec/new/%s.strehl-key-areas.json'%case,'w'),indent=1)
def keep(f): return [('Skin %d'%(i+1),a['shape'],'keep') for i,a in enumerate(json.load(open('rec/%s.json'%f)))]
def black(k): return [('Ground',dict(kind='polygon',points=[[x/W,y/H] for x,y in BLACK[k]]),'black')]
if __name__=='__main__':
    for base,k in (('jav','jav'),('dfly','dfly'),('dfly-seed','dfly')):
        put(base+'-none',base,[]); put(base+'-keep',base,keep('area-'+k)); put(base+'-sloppy',base,keep('area-%s-sloppy'%k))
        put(base+'-none-r',base,[],1.0); put(base+'-keep-r',base,keep('area-'+k),1.0)
        put(base+'-black',base,keep('area-%s-sloppy'%k)+black(k))
    put('third-none','third',[]) if False else None
