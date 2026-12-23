import pathlib
s=pathlib.Path('C:/strehl-scratch/impl/qf-c25/time25.py').read_text(encoding='utf-8')
def r(a,b):
    global s
    assert s.count(a)==1,a[:70]
    s=s.replace(a,b)
r('"""Candidate 25, stage 4:','"""THE QUESTION OF THE LATER RENDERS: time25.py with more arms (a byte copy of candidate 24\'s program; a new build of its source), the\nprocess\'s CPU seconds, page faults and bytes read and written, and the processor\'s performance (% of its base clock) 8 s into the run.\nResults in timing-b/. What follows is time25.py\'s own text.\n\nCandidate 25, stage 4:')
r("OUT = S / 'timing'","OUT = S / 'timing-b'\nCOPY, REBUILT = str(S / 'copy24' / 'strehl-cli.exe'), str(S / 'rebuilt24' / 'strehl-cli.exe')")
r("SW = {'unset': {}, 'c24': {},","SW = {'unset': {}, 'c24': {}, 'copy': {}, 'rebuilt': {},")
r("exe = C24 if arm == 'c24' else EXE","exe = {'c24': C24, 'copy': COPY, 'rebuilt': REBUILT}.get(arm, EXE)")
r("    low, present, load, why = free, False, [], ''\n","    low, present, load, why = free, False, [], ''\n    last, perf = {}, None\n")
r("            low = min(low, L.gb())\n","""            low = min(low, L.gb())
            try:
                t, io = me.cpu_times(), me.io_counters()
                last = dict(user_s=round(t.user, 1), kernel_s=round(t.system, 1), page_faults=me.memory_info().num_page_faults, read_mb=round(io.read_bytes / 1e6), write_mb=round(io.write_bytes / 1e6))
            except psutil.Error:
                pass
            if n == 16:
                perf = subprocess.Popen(['typeperf', '-sc', '2', '-si', '1', r'\\Processor Information(_Total)\\% Processor Performance'], stdout=subprocess.PIPE, text=True, creationflags=0x4000)
""")
r("    after, _, wow = probe()\n","    after, _, wow = probe()\n    clock = [round(float(x), 1) for x in re.findall(r'\",\"([\\d.]+)\"', perf.communicate()[0])] if perf else []\n")
r("    r = dict(tag=tag,","    r = dict(last, clock_pct_of_base=clock, exe=exe, exe_sha=L.sha(exe)[:16], tag=tag,")
pathlib.Path('C:/strehl-scratch/impl/qf-c25/time25b.py').write_text(s,encoding='utf-8',newline='\n')
import random
SEED=25122301; rnd=random.Random(SEED); o=[f'# seed {SEED}: later device renders in a shuffled order. The copy has candidate 24\'s bytes, so it uses the same cache.']
J=[(st,a,k) for st in('typ','dfly') for a in('c24','copy','unset') for k in(1,2,3)]; rnd.shuffle(J)
W={'typ':'cc01f466','dfly':'75458842'}
for st,a,k in J: o.append(f"{st}-b{k} {a} second {st} t-{st}-{'c24' if a=='copy' else a} gpu {W[st]}")
pathlib.Path('C:/strehl-scratch/impl/qf-c25/timing-3.txt').write_text('\n'.join(o)+'\n',newline='\n'); print('\n'.join(o))
