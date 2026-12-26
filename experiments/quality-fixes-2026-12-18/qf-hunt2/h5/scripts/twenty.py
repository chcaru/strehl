"""The places of one flag at steps, in rank order, for sheet.py.  python twenty.py <folder> <flag> <from> <to> [clear: not at the darkest value and not the layer's]"""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import json
P = [p for p in json.load(open(sys.argv[1] + '/places.json'))[sys.argv[2]] if p['step'] >= .5]
if 'clear' in sys.argv:
    P = [p for p in P if p['floor'] <= .5 and p['bare'] >= .5]
for i, p in enumerate(P[int(sys.argv[3]):int(sys.argv[4])], int(sys.argv[3])):
    print('%d,%d,%s%d' % (p['x'], p['y'], sys.argv[2], i))
    print('%s%d' % (sys.argv[2], i), {k: v for k, v in p.items() if k not in ('box', 'kind')}, file=sys.stderr)
