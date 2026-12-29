"""count.py PICTURE.tif OUT.json : every bar of a finished picture, the strongest first"""
import collections, hashlib, json, pathlib, sys
import tifffile
sys.path.insert(0, str(pathlib.Path(__file__).parent)); from bars import count
f, out = sys.argv[1:3]
try: a = tifffile.memmap(f, mode='r')
except ValueError: a = tifffile.imread(f)
b = count(lambda p, q: a[p:q, :, :3], len(a), whole=True); kinds = collections.Counter(k['kind'] for k in b); bars = [k for k in b if k['kind'] == 'bar']
json.dump(dict(picture=pathlib.Path(f).name, sha256=hashlib.sha256(pathlib.Path(f).read_bytes()).hexdigest(), size=a.shape[1::-1], kinds=kinds, bars=bars, dots=[[k['x'], k['y'], k['strength']] for k in b if k['kind'] == 'dot']), open(out, 'w'))
print(pathlib.Path(f).name, a.shape, a.dtype, dict(kinds), 'upright', sum(k['way'] == 'upright' for k in bars), 'level', sum(k['way'] == 'level' for k in bars))
print('  long:', dict(sorted(collections.Counter(k['long'] for k in bars).items()))); print('  strongest:', [(k['x'], k['y'], k['long'], k['strength'], k['way']) for k in bars[:12]])
