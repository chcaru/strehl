"""Puts the reference arrays of a window into ref/ and writes their list. python ref.py <window>[:suffix] ..."""
import sys, json, hashlib, pathlib, numpy as np, bench
H=pathlib.Path('G:/strehl-work/qf-pitdiscs'); R=H/'ref'; R.mkdir(exist_ok=True); L=json.load(open(R/'list.json')) if (R/'list.json').exists() else {}
for a in sys.argv[1:]:
    w,_,suf=a.partition(':'); o=H/'r2/run'/w/'out'; about=json.load(open(H/'r2/store'/w/'window.json')) if (H/'r2/store'/w/'window.json').exists() else json.load(open(f'G:/strehl-work/tb3-window/store3/{w}/window.json')); x,y,wd,hg=about['rect']; corner={'beetle':(3072,2560),'scarab':(3584,3916),'dragonfly':(1536,1576)}[w]
    for name,src,what in ([('today','my-rule',"today's merge, haze rule on, clamped"),('q3','v-Q3','the form Q3, clamped'),('q3-mask','m-Q3','where Q3 acts, 0 to 1, a value a site')] if not suf else [('q3-'+suf,'v-Q3'+suf,'the form after '+suf),('q3-%s-mask'%suf,'m-Q3'+suf,'where it acts')]):
        v=np.load(o/f'{src}.npy').astype('<f4'); f=R/f'{w}-{name}.npy'; np.save(f,v)
        L[f.name]=dict(what=what,shape=list(v.shape),lies='upright, [row, column, red green blue], DN' if v.ndim==3 else "as the window's file, on the merge's grid, [row, column]",corner_xy=list(corner) if v.ndim==3 else None,rect_on_the_merge_grid=[x,y,wd,hg],sha256_of_values=hashlib.sha256(v.tobytes()).hexdigest(),sha256_of_file=hashlib.sha256(f.read_bytes()).hexdigest(),made_by='bash make-ref%s.sh %s %d'%('4' if suf else '',w,len(about['frames'])))
json.dump(L,open(R/'list.json','w'),indent=1)
for k,v in L.items(): print(k,v['shape'],v['sha256_of_values'][:16])
