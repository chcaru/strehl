import re
B='G:/strehl-work/tb-review-finish/'; s=open(B+'second.md',encoding='utf-8').read(); r=open(B+'review-finish-cut.md',encoding='utf-8').read()
s=s.replace('BREAKS','''MEASURED: `take=` on a source, on a missing part and on a place is
refused before a row starts.

Eleven checks were taken out one at a time, each run against the tests that should see it. The two
new *hole* tests fail with their check out, as claimed. Seen: another source, a crumb or hair that is
gone, a missing part, what a let source did, the upright picture. **Not seen by those tests: six.** The
least of the three colours made their mean; form without strength; `outline` in `take` for a piece that
was never asked; a freed piece that frees its neighbours; a changed kept file said aloud in the call
(`finishes.py --check` still finds it); the red line on both pictures. The code is right in all six, on
the real merges here. Nothing would tell if it broke.''')
s=s.replace('SUITE','`test-bench-remake.py`: 27 tests, all pass. `outline` in `take` was tried before any question only.')
s=s.replace('## What is left, and does not bar\n','## What is left, and does not bar\n\n0. A test each for the six breakages that none sees (point 4).',1).replace('(point 4).\n1. The','(point 4).\n1. The')
s=s.replace('0. A test each for the six breakages that none sees (point 4).\n\n','1. A test each for the six breakages that none sees (point 4).\n').replace('\n5. The owner has','\n6. The owner has').replace('\n4. The status','\n5. The status').replace('\n3. The hairs','\n4. The hairs').replace('\n2. A wider','\n3. A wider').replace('\n1. The kept source','\n2. The kept source')
i=r.index('## Kept'); k='''## Kept

In the reviewer's scratch folder: this page, `sheet-4595-977.png`, and in `keep/` the small scripts with
their logs and pictures of both reads. After the first read a safety check refused the deletion of about
4 GB (`mut`, `plant-1`, `plant-2`, `out`, `news`, `store`), and it was not tried again. The second read put
its own finished files into `out`. Nobody needs those folders.
'''
t=r[:i].rstrip('\n')+'\n'+s.rstrip('\n')+'\n\n'+k
open(B+'review-finish-cut.md','w',encoding='utf-8',newline='\n').write(t)
for n,l in enumerate(t.splitlines(),1):
    if len(l)>104 and not l.startswith('|'): print(n,len(l),l[:60])
    if '\u2014' in l or re.search(r'\b\d\d:\d\d\b',l): print('!',n,l[:80])
