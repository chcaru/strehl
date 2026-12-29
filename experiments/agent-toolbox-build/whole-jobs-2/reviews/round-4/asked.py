"""asked.py TREE: what the search answers to every kept question of a tree: one JSON line a question"""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import json, importlib.util
sys.path.insert(0, sys.argv[1] + '/scripts')
s = importlib.util.spec_from_file_location('th', sys.argv[1] + '/scripts/test-help.py'); T = importlib.util.module_from_spec(s); sys.modules['th'] = T; s.loader.exec_module(T)
from bench.asked import read
a = T.Asking.made()
for name, rows in T.Asking.sets().items():
    for q, right in rows: print(json.dumps([name, q, right, read(a.ask(q))]))
