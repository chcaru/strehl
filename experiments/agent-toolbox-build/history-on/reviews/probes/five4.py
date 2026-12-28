"""five4.py <test program> <rounds> <at once>: the author's own way: so many runs of every history test at once; which test fails, and its words."""
import collections, re, subprocess, sys, time
exe, rounds, wide = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); c = collections.Counter(); t0 = time.time()
for r in range(rounds):
    P = [subprocess.Popen([exe, 'history'], stdout=open(f'G:/strehl-work/tb-review-history-on/logs2/r4-five-{r}-{i}.txt', 'w'), stderr=subprocess.STDOUT) for i in range(wide)]
    [p.wait() for p in P]
    for i in range(wide):
        t = open(f'G:/strehl-work/tb-review-history-on/logs2/r4-five-{r}-{i}.txt', encoding='utf-8', errors='replace').read()
        for m in re.findall(r"^thread '([^']*)'[^\n]*\n([^\n]*(?:\n(?!note|thread|\n)[^\n]*){0,3})", t, re.M): c[(m[0], re.sub(r'\d{5,}', '#', m[1])[:600])] += 1
        c[re.search(r'test result: .*?;.*?;', t).group(0)] += 1
    print('round', r, round(time.time() - t0), 's', *(f'\n  {n} x {k}' for k, n in c.items()), flush=True)
