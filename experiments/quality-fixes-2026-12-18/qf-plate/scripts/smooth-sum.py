import json,sys,statistics as st,pathlib
S=pathlib.Path(sys.argv[1]);rows=json.loads((S/'rows.json').read_text())
print(rows['before'],'|',rows['after'],'| counts',rows['counts'])
out={}
for photo in('glitter-weevil','green-gold-scarab'):
    for ph in range(4):
        for m in('latency','frame_time','interval'):
            line=[]
            for arm in('today','new'):
                rs=[json.loads((S/r['name']/'result.json').read_text())['summary']['phases'][ph] for r in rows['rows'] if r['photo']==photo and r['arm']==arm and not r['warm']]
                name=rs[0]['name']
                if not rs[0][m].get('n'): break
                d={q:[x[m][q] for x in rs] for q in('p50_ms','p95_ms','p99_ms','max_ms','over_16_7ms','over_33ms')}
                out.setdefault(photo,{}).setdefault(name,{}).setdefault(m,{})[arm]={**d,'input_frames':[x['input_frames'] for x in rs],'valid':all(x['valid'] for x in rs)}
                line.append('%s %s'%(arm,' '.join('%s %.2f (%.2f-%.2f)'%(q[:-3],st.median(v),min(v),max(v)) for q,v in list(d.items())[:4])+' >33: %s'%d['over_33ms']))
            if line: print(photo[:7],name,m,'\n   '+'\n   '.join(line))
L=[r for r in rows['rows']]
print('cpu before',min(r['cpu before %'] for r in L),max(r['cpu before %'] for r in L),'during',{a:[r['cpu during %'] for r in L if r['arm']==a] for a in('today','new')},'gpu',sorted({r['gpu before'] for r in L}),'exits',{str(r['exit']) for r in L})
json.dump({'before':rows['before'],'after':rows['after'],'runs':rows['rows'],'per run':out},open(S/'summary.json','w'),indent=1)
