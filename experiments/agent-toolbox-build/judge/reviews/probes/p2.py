import re, json, pathlib, sys
import bench; J = sys.modules['bench.judge']
from bench import page as leaf
from names import gather, shape
A = pathlib.Path('G:/strehl-work/tb-judge'); W = pathlib.Path(r'C:\strehl-scratch\impl\wt\tb-review-judge')
g = {n: w for n, w in gather().items() if len(n) > 5}
texts = {}
for d in (A/'reader/out/deck', A/'reader-2/out/deck'):
    for n in ('answers.json','deck.json','record.json','page.html'): texts[f'{d.parent.parent.name}/{n}'] = (d/n).read_text('utf-8')
    texts[f'{d.parent.parent.name}/sealed'] = json.dumps(J._get_key(d/'key.sealed', json.loads(texts[f'{d.parent.parent.name}/deck.json'])['mark'])[0])
for f in (W/'experiments/agent-toolbox-build/judge').glob('*'): texts['committed/'+f.name] = f.read_text('utf-8')
for k, t in texts.items():
    hit = [n for n in g if re.search(rf'(?<![\w-]){re.escape(n)}(?![\w-])', t, re.I)]
    print(k, len(hit), [n if n in ('master.tiff','scarab-unset','scarab-cure3','strehl-scratch','strehl-work','qf-pitcard','tb3-window') or re.fullmatch('second-[a-z0-9-]+', n) else shape(n) for n in hit])
# control of this scan: the same scan finds a name that is put in
probe = next(n for n in g if re.match(r'.*\d.*', n)); print('control: planted name found', bool(re.search(rf'(?<![\w-]){re.escape(probe)}(?![\w-])', texts['committed/reader-1.json'] + ' ' + probe)))
# folders of captures: the parents in paths that are not on C: or G:\strehl-work
caps = set()
for f in [*pathlib.Path('G:/strehl-work/qf-pitcard/whole').glob('*/render.log'), *pathlib.Path('G:/strehl-work/tb3-window/store3').glob('*/window.json'), *pathlib.Path('G:/strehl-work/qf-pitcard').glob('**/stacks.json'), *pathlib.Path('G:/strehl-work/qf-pitcard/whole').glob('*/run.json')]:
    t = f.read_text('utf-8', errors='replace')[:3_000_000]
    for p in re.findall(r'\b([D-Fd-f]:(?:\\\\|\\|/)[^"\'\n<>|*?,]+)', t):
        caps.update(q for q in re.split(r'[\\/]+', p)[1:] if len(q) > 3)
print('capture-side names', len(caps), sorted({shape(c)[:40] for c in caps})[:20])
bad = 0
for n in caps:
    try: leaf.check_words(None, names=f'the cure of {n}'); bad += 1; print('   the door without S lets through', shape(n)[:40])
    except ValueError: pass
print('let through', bad, 'of', len(caps))
