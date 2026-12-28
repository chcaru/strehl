import contextlib, hashlib, importlib.util, io, json, os, pathlib, sys, time, unittest
from pathlib import Path
from unittest import mock
S = os.environ.get('TREE', 'C:/strehl-scratch/impl/wt/tb-review-wholejobs3') + '/scripts'
sys.path.insert(0, S)
s = importlib.util.spec_from_file_location('tw', S + '/test-bench-whole.py'); T = importlib.util.module_from_spec(s); sys.modules['tw'] = T; s.loader.exec_module(T)
bench, pace, render, whole = T.bench, T.pace, T.render, T.whole
say = lambda *a: print('   ', *a, file=sys.__stdout__, flush=True)
def go(cls, *names):
    r = unittest.TextTestRunner(verbosity=0, stream=io.StringIO()).run(unittest.TestSuite([cls(n) for n in names]))
    for _, e in r.failures + r.errors: say(e[-1500:])
