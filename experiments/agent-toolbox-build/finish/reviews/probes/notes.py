import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
# notes.py: the two notes by hand against the run.json beside each merge and the register; prints no value but of switches
import tomllib, json
sys.path.insert(0, r'C:\strehl-scratch\impl\wt\tb-review-finish\scripts'); sys.dont_write_bytecode = True
import bench; R = sys.modules['bench.remake']; F = R.Finish('green-scarab-a2')
for k in ('scarab-unset', 'scarab-cure3'):
    p = 'G:/strehl-work/qf-pitcard/whole/%s/' % k; run = json.load(open(p + 'run.json')); fresh = tomllib.loads(R.note_of(p + 'master.tiff'))['merge'][0]; there = next(m for m in F.card['merge'] if m['sha256'] == fresh['sha256'])
    print(k, 'note equal to one made now:', fresh == there, '; set of run.json equal to its switches:', {a: str(b) for a, b in run['set'].items()} == there['switches'], '; other keys of run.json:', [q for q in run if q != 'set'])
print('check():', R.check())
