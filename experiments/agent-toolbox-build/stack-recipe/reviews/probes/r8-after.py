"""Round eight, after r8-cut.py: the retry that never ends, by the other tests alone; and the mend of the false word, by my own cases."""
import os, pathlib, re, subprocess, sys
S = pathlib.Path(r'G:\strehl-work\tb-review-stackrecipe'); f = S / 'cut8/scripts/bench/withstack_lay.py'; true = f.read_text('utf-8'); t = S / 'cut8/scripts/test-bench-withstack.py'
f.write_text(true.replace('not in (5, 32) or last:', 'not in (5, 32):'), 'utf-8', newline='\n')
r = subprocess.run([sys.executable, '-B', str(t), '-k', 'test_o_who_never'], capture_output=True, encoding='utf-8', errors='replace', timeout=100).stderr; print('never ends, test_o_who_never alone:', re.findall(r'^(Ran.*|OK.*|FAILED.*|AssertionError.*)$', r, re.M), flush=True)
A = 'left = _back(root, part if mine else None, wrote, first, made)'; B = 'isinstance(why, OSError) and (there'; assert true.count(A) == true.count(B) == 1
f.write_text(true.replace(A, 'gone, left = not os.path.lexists(part), _back(root, part if mine else None, wrote, first, made)').replace(B, 'isinstance(why, OSError) and gone and (there'), 'utf-8', newline='\n')
print(subprocess.run([sys.executable, '-B', str(S / 'r8-lay.py'), '3'], capture_output=True, encoding='utf-8', errors='replace', env=os.environ | {'TREE_OF': str(S / 'cut8/scripts')}).stdout, flush=True)
f.write_text(true, 'utf-8', newline='\n')
