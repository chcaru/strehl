"""Does the lane's first screen keep every name that stands on main's?"""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import re, subprocess
w = [set(re.findall(r'[a-z_]{3,}', subprocess.run([sys.executable, '-B', 'scripts/bench'], cwd=r, capture_output=True, text=True, encoding='utf-8').stdout)) for r in ('C:/dev/blog/death-of-software/projects/strehl', 'C:/strehl-scratch/impl/wt/tb-review-find2')]
print('gone from the first screen:', sorted(w[0] - w[1])); print('new:', sorted(w[1] - w[0]))
