"""Is the way out that render.held names a way out?"""
import os, sys, types; os.environ.pop('BENCH_LOCKS', None); os.environ['BENCH_HOME'] = os.environ['BENCH_STORE']
sys.path.insert(0, 'G:/strehl-work/tb-review-guards/tree2/scripts')
from unittest import mock
import bench; from bench import render, pace
with mock.patch.object(pace.psutil, 'virtual_memory', lambda: types.SimpleNamespace(total=16*2**30, available=14*2**30)):
    print('BENCH_LOCKS is set:', 'BENCH_LOCKS' in os.environ)
    try:
        with render.held('a render'): print('begins')
    except Exception as e: print(type(e).__name__, e)
    with pace.held('a develop'): print('pace: begins')
