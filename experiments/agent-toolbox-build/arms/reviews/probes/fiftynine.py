"""The merge switches that no kept window folds under, with their words in the register."""
import sys, importlib
sys.path.insert(0,'scripts')
import bench
A=importlib.import_module('bench.arms'); H=importlib.import_module('bench.help')
k=H._switches()
r=[n for n in k if k[n]['stage']=='merge' and n not in A.FOLDS and not n.startswith('STREHL_GLINT_LAYER')]
print(len(r)); [print(n,'|',k[n].get('what','')[:150]) for n in r]
print('-- after, others'); [print(n,'|',k[n].get('what','')[:110]) for n in k if k[n]['stage']=='after' and n not in A.FINISHES+A.ALONE]
print(set(k[n]['stage'] for n in k))
