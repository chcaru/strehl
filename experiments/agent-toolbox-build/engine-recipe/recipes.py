"""What each program says to a recipe that it may or may not know: python -B recipes.py <main's exe> <this branch's exe> <kept stack folder> <scratch>
The folder is the drawn stack of the test `a_render_given_its_own_restoration_writes_the_same_bytes` (tests/pits-whole.rs), kept with PITS_WHOLE_KEEP=1.
Only --recipe-check: nothing is rendered."""
import os, pathlib, subprocess, sys
M, N, st, G = sys.argv[1], sys.argv[2], pathlib.Path(sys.argv[3]), pathlib.Path(sys.argv[4])
files='15b43a446159ea3378350c9637307e1ccced9c0cd59753f657a83eebbf973331'
base='format = 0\n[stack]\nlabel = "drawn"\nfiles = "%s"\n[engine.settings]\npixel_shift = "remosaic"\n[merge]\nhaze = "relative-contrast"\n[merge.why]\nhaze = { reason = "a try", at = [[10, 10]] }\n'%files
env={k:v for k,v in os.environ.items() if not k.startswith('STREHL_')}
cases={'format 0':base,'format 1':base.replace('format = 0','format = 1'),'format 1 with a new section':base.replace('format = 0','format = 1')+'[[step]]\ndo = "mix"\n','format 0 with a new section':base+'[[step]]\ndo = "mix"\n','format 0 with an unknown key':base.replace('label','lable'),'a switch nobody knows':base.replace('haze = "rel','hase = "rel'),'a reason for no switch':base+'hase = { reason = "x", at = [[1, 1]] }\n'}
for n,t in cases.items():
    f=G/'x.recipe.toml'; f.write_text(t,'utf-8')
    for w,e in (('main',M),('mine',N)):
        r=subprocess.run([e,'stack',str(st/'made'),'--merge','pyramid','--srgb','--recipe',str(f),'--recipe-check'],env=env,capture_output=True,text=True,encoding='utf-8',errors='replace')
        t2=' '.join(r.stderr.split()); i=t2.find('Error'); i=i if i>=0 else t2.find('WARNING'); print(n,'|',w,'exit',r.returncode,'|',t2[i:][:420].replace(str(f),'FILE') if i>=0 else 'it may run here')
