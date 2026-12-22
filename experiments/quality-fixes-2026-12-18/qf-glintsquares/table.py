import json,pathlib,sys
import numpy as np
for f in sys.argv[1:]:
    L=json.load(open(f));l=L['list'];p=np.array([d['peak'] for d in l]);t=np.array([d['times_body'] for d in l]);s=np.array([max(d['box'][2:]) for d in l])
    q=lambda a:'/'.join('%.3g'%v for v in np.percentile(a,[0,50,100])) if len(a) else '-'
    print('%-22s glints %6d outlined %4d (%.2f %%) peak min/med/max %s  times body %s  side %s  channels %s'%(pathlib.Path(f).stem,L['glints'],L['outlined'],100*L['outlined']/L['glints'],q(p),q(t),q(s),{c:sum(d['channel']==c for d in l) for c in 'RGB'}))
