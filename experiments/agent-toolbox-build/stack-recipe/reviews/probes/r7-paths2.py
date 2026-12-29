"""Round seven: what Windows says of the one spelling that the guard did not stop, with and without it."""
import importlib.util, sys; s = importlib.util.spec_from_file_location('q', r'G:\strehl-work\tb-review-stackrecipe\r7-paths.py'); Q = importlib.util.module_from_spec(s); s.loader.exec_module(Q)
for step in Q.STEPS:
    for g in (False, True): print(step, 'guarded' if g else 'free', *Q.one('through GLOBALROOT', step, g))
