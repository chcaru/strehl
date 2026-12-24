"""The Adjusting row with three and four regions, candidate 26 and the lane: does the panel still fit?"""
import shoot; from shoot import *
def shot2(exe,name,photo,e,a,over,size): 
    old=shoot.NEW; shoot.NEW=exe
    try: shot(name,photo,e,a,over,size)
    finally: shoot.NEW=old
with held('shoot2',12.0):
    r=e['regions'][0]; e3=dict(e,regions=(e['regions']+[dict(r,id='region-9',name='Region 3')])[:3]); print(len(e['regions']),[x['name'] for x in e['regions']])
    shot2(OLD,'three-c26','dragonfly',e3,None,None,'1680x1050'); shot2(NEW,'three-new','dragonfly',e3,None,None,'1680x1050')
    shot2(NEW,'three-new-1280','dragonfly',e3,None,'develop-key-area','1280x860')
    e2=dict(e3,regions=e3['regions'][:2]); shot2(NEW,'two-new','dragonfly',e2,None,'develop-key-area','1680x1050')
