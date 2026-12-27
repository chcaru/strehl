import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
# run.py CONFIG.json : {"merge","out","root"?,"let","take","without"}; prints what remake says
import json, os, pathlib, traceback
W = r'C:\strehl-scratch\impl\wt\tb-review-finish\scripts'
sys.path.insert(0, W); sys.dont_write_bytecode = True
import bench
R = sys.modules['bench.remake']
c = json.load(open(sys.argv[1], encoding='utf-8'))
if c.get('root'): R.ROOT = pathlib.Path(c['root'])
S = bench.stack(c['merge'])
try:
    got = bench.remake('green-scarab-a2', on=S, out=c['out'], let=c.get('let'), take=c.get('take'), without=c.get('without'))
    print('SAME', got.same, 'PEAKS', got.peaks)
except R.Asks as why:
    print('ASKS', len(why.asks)); [print('  ', k, ':', v) for k, v in why.asks.items()]; print('SHEETS', why.sheets); json.dump(dict(why.asks), open(sys.argv[1].replace('.json','-asks.txt'),'w'))
except Exception as why:
    print('ENDED', type(why).__name__, why)
