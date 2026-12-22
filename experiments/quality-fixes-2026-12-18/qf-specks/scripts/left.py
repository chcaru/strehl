"""qf-specks: the finished picture and master at the hits the final rule leaves in (scarab). Run from the lane folder."""
import sys; sys.path.insert(0,'scripts')
import re, numpy as np, tifffile, pic, sp
S='C:/strehl-scratch/impl/qf-specks/'; R='C:/strehl-scratch/impl/restack/'
def sites(log):
    d={}
    for l in open(log,encoding='utf-8',errors='replace'):
        m=re.match(r'site hits       : plane (\d+): ',l)
        if m:
            for f,x,y,v,r,e,two in re.findall(r'(\S+?)\.ARW\S* \((\d+), (\d+)\) (\d+) -> (\d+) \(\+(\d+) DN(, second look)?\)',l):
                d[(int(m[1]),f.lower(),int(x),int(y))]=int(e)
    return d
import csv
# scarab: sites of around-rule3 (final condition not met), read in the final export and the master
rows=[tuple(re.findall(r'[-\d.]+',l)) for l in open('tables/before-final/around-rule3.txt') if l.startswith('   ')]
txt=open('tables/before-final/around-rule3.txt').read().split('scarab: ')[1].split('dragonfly: ')[0]
P=[[float(v) for v in re.findall(r'\d+\.?\d*',l)] for l in txt.splitlines() if l.startswith('   ')]
a=pic.nits(S+'out/gson-hdr.avif').max(2)
M=tifffile.memmap(S+'runs/gson/master.tiff',mode='r')
import glob
pic.CFG['x']=dict(log=S+'runs/gson/render.log',map=glob.glob(S+'work/gson/*.warpmap.txt')[0]); pl=pic.Place('x')
B=sp.base(sp.STACKS['scarab']); o=sorted(B)
L=['scarab, hits the final rule leaves in (first form took them): strength, then the finished full-size picture at the place','share plane shot (x, y) +DN -> master (X, Y): picture nits at the place (3 px), median within 20 px, 99.9 % within 20 px; master DN']
for q in P:
    s,p,m,x,y,e,b=q
    if (p,x,y)==(52,7613,2419): continue
    X,Y=pl.to_master(o.index(int(p)),int(m)-1,x,y); X,Y=int(round(float(X))),int(round(float(Y)))
    w=a[max(Y-20,0):Y+21,max(X-20,0):X+21]
    if not (4 < X < 9500 and 4 < Y < 6332): L.append('%.2f %3d %d (%d, %d) +%d -> cropped away' % (s,p,m,x,y,e)); continue
    L.append('%.2f %3d %d (%d, %d) +%d -> (%d, %d): %.2f, %.2f, %.2f; %.0f'%(s,p,m,x,y,e,X,Y,a[max(Y-3,0):Y+4,max(X-3,0):X+4].max(),np.median(w),np.percentile(w,99.9),float(M[max(Y-3,0):Y+4,max(X-3,0):X+4,:3].max())*15871))
open('tables/left-scarab.txt','w',newline='\n').write('\n'.join(L)+'\n'); print('\n'.join(L))
