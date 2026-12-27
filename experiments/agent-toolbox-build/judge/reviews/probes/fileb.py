import sys, pathlib
from bench import judge
R = pathlib.Path('G:/strehl-work/tb-review-judge')
k, s = sys.argv[1:]
d = judge(R/'d'/k)
if not d.filed: d.read((R/'r'/s/'answers.txt').read_text('utf-8'), by='a fresh reader who had the page only', before=0)
print(repr(d.counts)[:6000]); c = d.counts
rows = {q['n']: q for q in d.key if q['n']}; said = {q['n']: q for q in c.rows if q['n']}
print('--- grain cards'); [print(n, rows[n]['x'], rows[n]['y'], 'grain on', rows[n]['false'], 'said', said[n]['said'], said[n]['why']) for n in rows if rows[n]['check'] == 'grain']
print('--- nearer'); [print(n, q['kind'], q['x'], q['y'], q.get('new is'), q['why']) for n, q in sorted(said.items()) if not q['check'] and q.get('new is') != 'farther']
