"""E. The form of two reads on a first read whose haze rule begins at size 1, in the bench's replay: the arm the engine refuses.   python -B fine1.py <window> -> out/<window>-state-1
First the first read against the lane's own engine fold (haze from 1), then my own form (spec6.py, last6.py of qf-pitfit) unchanged on it. Nothing else differs from the engine's form."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(5.9)
import importlib, pathlib, runpy
sys.path.insert(0, 'C:/strehl-scratch/impl/wt/qf-review-pitdiscs/scripts'); W = sys.argv[1]
B = importlib.import_module('bench.replay'); B.FINEST = 1
P = pathlib.Path('G:/strehl-work/qf-review-pitfit'); sys.path.insert(0, str(P / 'py')); (P / 'out').mkdir(exist_ok=True)
sys.argv = ['spec6.py', W]; runpy.run_path(str(P / 'py/spec6.py'), run_name='__main__')
