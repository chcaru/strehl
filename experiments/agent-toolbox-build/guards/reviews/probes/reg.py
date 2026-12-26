import tomllib,re
d=tomllib.load(open('G:/strehl-work/tb-review-guards/tree/crates/strehl-cli/src/switches.toml','rb'))
for k,v in d.items():
    if not isinstance(v,dict): print(k,v); continue
    if v.get('form')=='path' and v.get('stage')!='machine': print('PATH, not machine:',k,v.get('stage'),'|',v['what'][:150])
for k,v in d.items():
    if isinstance(v,dict) and v.get('form')!='path' and re.search(r'file|writ|path|folder|dump|log',v.get('what','')+k,re.I): print('text?',k,v.get('form'),v.get('values'),'|',v['what'][:170])
for k,v in d.items():
    if isinstance(v,dict) and v.get('form')=='path' and v.get('stage')=='machine': print('PATH m:',k,'|',v['what'][:170])
