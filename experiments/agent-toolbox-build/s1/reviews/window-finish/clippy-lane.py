import re,subprocess,os,sys
os.chdir('C:/strehl-scratch/impl/wt/tb-review-window-finish'); base=subprocess.run(['git','merge-base','main','HEAD'],capture_output=True,text=True).stdout.strip()
def mine(f):
    d=subprocess.run(['git','diff','-U0',base,'--',f],capture_output=True,encoding='utf8').stdout; s=set()
    for m in re.finditer(r'^@@ -\S+ \+(\d+)(?:,(\d+))? @@',d,re.M): a,n=int(m[1]),int(m[2] or 1); s|=set(range(a,a+n))
    return s
t=open('G:/strehl-work/tb-review-window-finish/log/clippy.log',encoding='utf8',errors='replace').read(); al=set(re.findall(r'--> (crates\\[^:\s]*\.rs):(\d+):',t)); own={}
hit=[]
for f,l in sorted(al):
    f=os.path.normpath(f).replace('\\','/'); own.setdefault(f,mine(f)); hit+= [(f,l)] if int(l) in own[f] else []
print('base',base,'places',len(al),'on the lane\'s lines',hit, re.findall(r'generated \d+ warnings?[^\n]*',t))
