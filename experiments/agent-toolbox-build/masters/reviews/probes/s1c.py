import json,hashlib,pathlib,os,time
for p in ('G:/strehl-work/qf-glintlines/work/beetle-finish.json','G:/strehl-work/qf-joinblack/round4/fin/beetle/numbers.json'):
    b=open(p,'rb').read(); d=json.loads(b); print(p[17:],hashlib.sha256(b).hexdigest()[:12],time.ctime(os.path.getmtime(p)),{k:(v if k in('gains','noise','ceiling','ceilings','subject','stops','beyond') else (str(v)[:70] if '\\' not in str(v) else 'path')) for k,v in d.items() if k!='restoration'}, [ (k['radius'],round(sum(k['taps']),4),round(max(k['taps']),4)) for k in d['restoration']['Kernels']])
w=json.load(open('G:/strehl-work/tb3-window/store3/beetle/window.json')); print(w['key'][:12],w['build'][:12]); s=w['stack']; print(type(s[0]).__name__, list(s[0])[:6] if isinstance(s[0],dict) else len(str(s[0])))
