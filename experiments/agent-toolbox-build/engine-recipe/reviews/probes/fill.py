p='G:/strehl-work/tb-review-engine-recipe/review-engine-recipe.md'; t=open(p,encoding='utf8').read()
last='''    python -B last2.py        (last2.log; before it, whole.log)

MEASURED on a small drawn stack. The same master and the same photograph px on the card and on the processor:

| Render | Main | Mine |
| --- | --- | --- |
| switch off | `f7283726b744` | `f7283726b744`, and the same list of files |
| a restoration given | passed over in silence | `30ff36300fd3` |
| given, with pits two-reads | not asked | `ab990773e493` |

This stack is too small to have its restoration designed. A whole render that designs one, main against
mine, I did not repeat: the windows stand for it, and the lane's own `off.py` says the same bytes.

- A file of another make under the record's name stays when nothing is restored, and is written over when
  something is.
- **The hash in `.made.toml` can be wrong.** Master deleted, its own record named, the same output folder:
  taken `a2ee74891d10`, noted `d27f1521318a`, which is the file that the render wrote. Rare, for the engine
  refuses a master that exists.'''
m7='''| the given kernels, in the big test on the processor | `a_render_given_its_own_restoration_writes_the_same_bytes` |'''
for a,b in (('@@LAST2@@',last),('@@M7@@',m7),('376 of them Python with 99','409 of them Python and 99')): assert t.count(a)==1,a; t=t.replace(a,b)
open(p,'w',encoding='utf8',newline='\n').write(t); print('\u2014' in t, t.count('@@'))
