import json,pathlib
for p in sorted(pathlib.Path('G:/strehl-work/tb3-window/store3').glob('*/window.json')):
    j=json.loads(p.read_text('utf-8')); print(p.parent.name, {k:str(v)[:60] for k,v in j.items() if k in('program','version','build','fold','sha','engine')}, 'dirty' in json.dumps(j), (p.parent/'finish.json').exists())
