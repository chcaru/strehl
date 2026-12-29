import sys, os; sys.path.insert(0, r'C:\strehl-scratch\impl\wt\tb-review-stackrecipe\scripts')
os.environ['BENCH_STORE'] = r'G:\strehl-work\tb-review-stackrecipe\made5'
import bench; print(len(list(bench.made_stack(r'G:\strehl-work\tb-review-stackrecipe\made5').single.glob('*.ARW'))))
