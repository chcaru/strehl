import numpy as np, replay as r
w=r.window(); G=r.G; lo,hi=(np.load(G/f'out/{n}.npy') for n in('lo','hi'))
for n in('plain','rule'):
    a=np.load(G/f'out/raw-{n}.npy'); under=(lo-a)[1]; over=(a-hi)[1]
    print(n,'green: below the darkest plane by more than 0/5/20/50/100/200/500 DN, share of the wide window %', [round(100*float((under>t).mean()),2) for t in(0,5,20,50,100,200,500)], 'above the brightest', [round(100*float((over>t).mean()),2) for t in (0,5,20,50,100,200,500)])
