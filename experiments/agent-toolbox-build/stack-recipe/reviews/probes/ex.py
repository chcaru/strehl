import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
sys.path.insert(0, r'C:\strehl-scratch\impl\wt\tb-review-stackrecipe\scripts')
from bench import *
m = made_stack(); print(sorted(p.suffix for p in m.stack.iterdir())[:3], len(list(m.stack.iterdir())))
print(keep_recipe(m.stack).name); print(run_recipe(m.stack))
