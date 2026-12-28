import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
# go.py FINISH MASTER OUT [WORDS.json]: remake, and what it asks or gives, on this review's worktree
import json
sys.path.insert(0, r'C:\strehl-scratch\impl\wt\tb-review-finish2\scripts'); sys.dont_write_bytecode = True
from bench import *; import bench; R = sys.modules['bench.remake']
f, m, o = sys.argv[1:4]; w = json.load(open(sys.argv[4], encoding='utf-8')) if len(sys.argv) > 4 else {}
try: got = remake(f, on=stack(m), out=o, **w); print(got); print('SAME', got.same, got.peaks)
except R.Asks as e: print('ASKS', len(e.asks)); [print('  ', k, ':', v) for k, v in e.asks.items()]; print('SHEETS', e.sheets); json.dump(dict(e.asks), open(o + '-asks.json', 'w'))
except Exception as e: print('ENDED', type(e).__name__, e)
