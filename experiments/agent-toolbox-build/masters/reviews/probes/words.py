"""Plain questions of mine, and whether the search leads to the call meant (among all names it gives). python words.py"""
import subprocess, sys, re
B = 'C:/strehl-scratch/impl/wt/tb-review-masters/scripts/bench'
Q = [('a new render came back, can I trust it', 'first_look'), ('someone handed me a master, what was it made with', 'first_look renders'), ('did the render really use the flag I set', 'first_look lies_on'), ('two masters look almost alike, why do they differ', 'first_look lies_on'), ('prove that this file is what its label says', 'lies_on first_look'),
     ('put the highlights of render B onto render A', 'mix'), ('use the glints of the second render in the first', 'mix'), ('which areas did my mask touch', 'pieces'), ('pick random spots inside the masked area', 'pieces'), ('is the master shifted against the window', 'lies_on')]
n = 0
for q, want in Q:
    t = subprocess.run([sys.executable, '-B', B, q], capture_output=True, text=True, encoding='utf-8', errors='replace').stdout; names = re.findall(r'^\s*(\w+) \((?:a call|a page|for a|not built)', t, re.M); ok = any(w in names for w in want.split()); n += ok; print('yes' if ok else 'NO ', q, '->', names)
print(n, 'of', len(Q))
