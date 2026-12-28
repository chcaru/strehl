"""Three renders for the newcomer's try: one is not what its record says."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import glob, hashlib, json, pathlib, shutil
W=pathlib.Path('G:/strehl-work'); O=W/'tb-masters/try'; O.mkdir(exist_ok=True)
N=next((W/'qf-scarabglints/whole/green-scarab').glob('hand-*')); C=W/'qf-pitcard/whole/scarab-cure3'
sha=lambda p: hashlib.file_digest(open(p,'rb'),'sha256').hexdigest()
run=json.loads((N/'run.json').read_text('utf-8')); log=(N/'render.log').read_text('utf-8',errors='replace')
import re, cv2, numpy as np, tifffile
def other(file):
    """The cure's light, drawn a little stronger: not the render that its record will name."""
    m=tifffile.memmap(file,mode='r+'); src=tifffile.memmap(C/'master.tiff',mode='r')
    for a in range(0,len(m),512):
        lo,hi=max(0,a-16),min(len(m),a+528); v=np.array(src[lo:hi]); v=v+.03*(v-cv2.GaussianBlur(v,(0,0),1.1)); m[a:a+512]=v[a-lo:a-lo+512]
    m.flush()
log='\n'.join(l for l in log.splitlines() if re.match(r'gpu fold  |optical restore|\s+[RGB]: cutoff|detail  ',l))
for name,light in (('skin',C),('a',C),('b',N)):
    d=O/name; d.mkdir(exist_ok=True); shutil.copyfile(light/'master.tiff',d/'master.tiff')
    if name=='a': other(d/'master.tiff')
    s=sha(d/'master.tiff')
    if name=='skin':
        old=json.loads((C/'run.json').read_text('utf-8')); (d/'run.json').write_text(json.dumps({'set':old['set'],'exit':0,'exe_sha256':old['exe_sha256'],'master_sha256':s}))
    else:
        r={k:run[k] for k in ('switches','exit','stopped','capture_unchanged','key')}|{'master':s}
        r['switches']={k:v for k,v in r['switches'].items() if '\\' not in v}; (d/'run.json').write_text(json.dumps(r))
        t=(N/'master.tiff.made.toml').read_text('utf-8'); (d/'master.tiff.made.toml').write_text(re.sub(r'picture_sha256 = "\w+"',f'picture_sha256 = "{s}"',t),'utf-8'); (d/'render.log').write_text(log,'utf-8')
    print(name,s[:12])
