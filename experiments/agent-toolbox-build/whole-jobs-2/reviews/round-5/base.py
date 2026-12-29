import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import contextlib, hashlib, importlib.util, io, json, os, pathlib, shutil, subprocess, threading, time, unittest
from pathlib import Path
from unittest import mock
S = os.environ.get('TREE', 'C:/strehl-scratch/impl/wt/tb-review-wholejobs4') + '/scripts'
sys.path.insert(0, S)
s = importlib.util.spec_from_file_location('tw', S + '/test-bench-whole.py'); T = importlib.util.module_from_spec(s); sys.modules['tw'] = T; s.loader.exec_module(T)
bench, pace, render, whole = T.bench, T.pace, T.render, T.whole
closed = pace.closed
say = lambda *a: print(*a, file=sys.__stdout__, flush=True)
