import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
# as in part one: whole frame, mean of RGB. A jump = the change against the mean of the changes just before and after it.
import subprocess, numpy as np
B='G:/strehl-work/tb-wild2/bundle/'
def lap(g): return float(np.abs(g[1:-1,1:-1]*4-g[:-2,1:-1]-g[2:,1:-1]-g[1:-1,:-2]-g[1:-1,2:]).mean())
for n,fps in (('09-it-never-lived',30),('09-it-never-lived-second',30),('01-the-coast',30),('01-the-coast-second',30),('07-its-light-on-the-table',30),('10-a-road-of-its-own',60)):
    k=[i for i,x in enumerate(subprocess.run(['ffprobe','-v','error','-show_entries','frame=pict_type','-of','csv=p=0',B+n+'.mp4'],capture_output=True,text=True).stdout.split()) if x[0]=='I']
    p=subprocess.Popen(['ffmpeg','-v','error','-i',B+n+'.mp4','-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE); L=[]
    while True:
        b=p.stdout.read(1080*1350*3)
        if len(b)<1080*1350*3: break
        L.append(lap(np.frombuffer(b,np.uint8).reshape(1350,1080,3).astype(np.float32).mean(2)))
    L=np.array(L); r=np.diff(L)/L[:-1]*100; c=np.r_[r[0],r,r[-1]]; e=np.abs(r-np.array([np.median(c[max(0,i-2):i+5]) for i in range(len(r))]))
    print('==',n,'key frames',k,'whole',[(i,round(float(L[i-1]),2),round(float(L[i]),2),'%.1f%%'%r[i-1]) for i in k if i],'loop %.2f -> %.2f'%(L[-1],L[0]))
    for w,q in (('largest change',np.abs(r)),('largest against neighbours',e)): print('  ',w,[(int(i+1),round((i+1)/fps,2),'%.1f%%'%q[i],round(float(L[i+1]),2)) for i in np.argsort(q)[::-1][:6]],flush=True)
