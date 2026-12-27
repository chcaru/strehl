import json, urllib.request, re, sys
pins=re.findall(r'^([\w.-]+)==(\S+)', open(sys.argv[1],encoding='utf-8').read(), re.M)
tot=0
for n,v in pins:
    d=json.load(urllib.request.urlopen(f'https://pypi.org/pypi/{n}/{v}/json',timeout=60))
    fs=d['urls']; tags=sorted({f['filename'].rsplit('-',3)[-3] for f in fs if f['filename'].endswith('.whl')})
    win=[(f['filename'],round(f['size']/1e6,1)) for f in fs if f['filename'].endswith(('win_amd64.whl','none-any.whl')) and re.search('cp312|abi3|py3|cp3[67]',f['filename'])]
    plats=sorted({re.sub(r'_\d+|\d+','',f['filename'].rsplit('-',1)[-1][:-4])[:18] for f in fs if f['filename'].endswith('.whl')})
    print(n,v,'yanked' if any(f['yanked'] for f in fs) else '',tags,'sdist' if any(f['packagetype']=='sdist' for f in fs) else 'NO SDIST',plats); print('    ',win)
