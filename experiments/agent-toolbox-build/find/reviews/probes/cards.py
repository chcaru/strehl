import sys; sys.path.insert(0, 'C:/strehl-scratch/impl/wt/tb-review-find/scripts')
import bench; H = sys.modules['bench.help']
for kind, name, s, said, little in H._cards():
    if kind != 'word': print(f'{name} ({kind}): {s}')
