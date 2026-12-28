"""Ten new plain questions of mine, written before I read the pages' words again; then the pages whose hint in "More pages" was shortened."""
import subprocess, sys, re
B = 'C:/strehl-scratch/impl/wt/tb-review-masters/scripts/bench'
Q = [('is this render finished or did it break halfway', 'first_look'), ('are there broken pixels in the big file', 'first_look'), ('which program made this master', 'first_look'), ('I have a tiff from last week and no notes', 'first_look renders'),
     ('is the whole picture the same as my small trial', 'lies_on'), ('the full render does not match what fold gave me', 'lies_on'),
     ('take the eyes from one render and leave the rest', 'mix'), ('replace a bad area in a master with another render', 'mix'),
     ('how many separate spots did I change', 'pieces'), ('show me everything I altered, one by one', 'pieces')]
H = [('try three sets of switches at one place', 'arms'), ('which switch does what', 'arms price'), ('how strongly is it drawn', 'drawing'), ('put a merge next to the shots', 'sheet'), ('is one merge noisier', 'noise_in'), ('compare two merges without knowing which is which', 'judge blind')]
for name, some in (('new', Q), ('shortened hints', H)):
    n = 0
    for q, want in some:
        t = subprocess.run([sys.executable, '-B', B, q], capture_output=True, text=True, encoding='utf-8', errors='replace').stdout; names = re.findall(r'^\s*(\w+) \((?:a call|a page|for a|not built)', t, re.M); ok = any(w in names for w in want.split()); n += ok; print('yes' if ok else 'NO ', q, '->', names, flush=True)
    print(name, n, 'of', len(some))
