p='G:/strehl-work/tb-review-wholejobs3/review-wholejobs3.md'; t=open(p,encoding='utf-8').read()
t=t.replace('@@LOAD@@','''**The whole set beside a load of my own** (`loaded.py`): four Python loops, on the same four cores as the set.

| Run | Passed | Seconds |
| --- | --- | --- |
| 1, loops at normal priority, ended after 11 minutes | 86 of 86 | 1353 |
| 2, loops below normal, as the engine is | 86 of 86 | 697 |
| 3, the same | 86 of 86 | 854 |
| calm | 86 of 86 | 694 |

In run 1 the loops left the engine nothing at all: a program of one second had not begun after ten minutes. The
test waited, and passed once the loops were gone. The author saw this too. In run 2 each loop had 516 seconds
of processor in 698. The second run beside a load was as quick as the calm one, so it was no heavy load.''')
open(p,'w',encoding='utf-8',newline='\n').write(t)
