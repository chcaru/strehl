"""The author's displays against mine: every place of its three phone sheets (68 px) developed again from the finished arrays by this script.   python -B sheetcheck.py"""
from lib4 import *
PL={'scarab':[(4137,4517),(4869,4976),(4143,5224),(4201,5394),(4316,5044)],'dragonfly':[(3155,4707),(3332,4087),(2392,4741),(1809,2686),(1844,5569),(2720,3514)],'beetle':[(4671,3003),(4925,3714),(5062,3605),(4345,4118)]}
for n,L in PL.items():
    S=photograph(n); X,Y,w,h=frame(n); bad=k=0
    for x,y in L[::2]:
        for a in ('today','today, guard','rule, guard','rule, no layer'):
            for t,e in (('as-developed',0),('dark',-2.5),('bright',2.)):
                x0,y0=max(x-40,X),max(y-40,Y); v=np.ascontiguousarray(arm(n,a)[y0-Y:y+40-Y,x0-X:x+40-X]); m=drawn(S,x0,y0,v,(x-30,y-30,60,60),lib3.OWN[n]+e); q=seen(n,a,t)[y-30-Y:y+30-Y,x-30-X:x+30-X]; bad+=int((m!=q).sum()); k+=1
    print(n,k,'crops,',bad,'values apart',flush=True)
