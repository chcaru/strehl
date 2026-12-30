"""rem.py COPY OUT: the reader's nine removals, then the author's list, each asked by one group of tests after another until one turns red. The flag and the room are looked at before every start; what OUT holds is not asked again."""
import glob, json, pathlib, re, subprocess, sys
top, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
def lists(path):
    s = pathlib.Path(path).read_text('utf-8'); a = s.index('\nsome = [') + 1; b = s.index('\n]\n', a) + 3
    n = dict(LAID=['WhatARowLaid'], HOLD=['AFinishThatCutsAtBlack', 'AToneThatIsOfTheMerge', 'ThroughAFinish'], GIVE=['WhatAMendTakes', 'OnePixel'], SMALL=['WhatFell', 'OnePixel'], PLACE=['LightOfAnotherPlace', 'ThroughAFinish.test_light_of_another_place_is_not_laid'])
    exec(s[a:b], n); return n['some']
theirs = [q for q in lists(top / 'experiments/agent-toolbox-build/near/removals-4.py') if q[2]]
new = next(i for i, q in enumerate(theirs) if q[0].startswith('a cut file is read'))
todo = lists(pathlib.Path(__file__).with_name('mine.py')) + theirs[new:]
GUARDED = r"import sys, runpy, pathlib; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5); sys.argv = sys.argv[1:]; sys.path.insert(0, str(pathlib.Path(sys.argv[0]).parent)); runpy.run_path(sys.argv[0], run_name='__main__')"
done = set(l.split(' | ')[0] for l in out.read_text('utf-8').splitlines()) if out.is_file() else set()
def tell(*a):
    with out.open('a', encoding='utf-8', newline='\n') as f: f.write(' | '.join(map(str, a)) + '\n')
for what, file, was, now, by in todo:
    if what in done: continue
    p = top / 'scripts/bench' / f'{file}.py'; text = p.read_bytes().decode('utf-8').replace('\r\n', '\n')
    if text.count(was) != 1: tell(what, 'NOT TRIED', text.count(was)); continue
    ran = []
    for group in by:
        if glob.glob('C:/strehl-scratch/impl/locks/*quiet*'): sys.exit('quiet flag: stopped before ' + what)
        room = int(re.search(r'room_gb=(-?\d+)', subprocess.run(['pwsh', '-NoProfile', '-File', 'C:/strehl-scratch/impl/root/mem.ps1'], capture_output=True, text=True).stdout)[1])
        if room < 8: sys.exit(f'room {room}: stopped before ' + what)
        try:
            p.write_text(text.replace(was, now), 'utf-8', newline='\n')
            said = subprocess.run([sys.executable, '-B', '-c', GUARDED, str(top / 'scripts/test-bench-near.py'), group], capture_output=True, text=True, encoding='utf-8', errors='replace', cwd=top).stderr
        finally: p.write_text(text, 'utf-8', newline='\n')
        red = sorted(set(re.findall(r'^(?:FAIL|ERROR): (\S+)', said, re.M))); ran.append(group + ' ' + ''.join(re.findall(r'^Ran (\d+)', said, re.M)))
        if red: break
    tell(what, 'RED' if red else 'GREEN', red[:2], ran, *(said.strip().splitlines()[-4:-3] if red == ['setUpClass'] else []), *[l for l in said.splitlines() if re.match(r'\w*(Error|Refused|Exit)\b', l)][-1:])
print('through')
