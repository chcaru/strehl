"""Line H, the answers written down before the key was opened, and the key laid beside them. python judged.py <window>
Marks a crop: 3 natural, 2 between, 1 swollen, ringed, square or flat. Faults named with the crop."""
import sys, json
from common import OUT
M = dict(scarab=([1, 1, 3, 3, 1.5, 3, 2, 3, 1, 3, 1, 2.5, 1, 3, 1, 1, 3, 3, 3, 3, 3, 1, 1, 1, 3, 1, 3, 3, 1, 3, 2, 3, 3, 3, 3, 1, 1, 1, 3, 1, 3, 1, 3, 2, 2.5, 1],
    {11: 'coloured px at the top of the rim', 17: 'green px on the glint', 26: 'dark notch at the rim', 44: 'yellowish specks in the skin', 13: 'dark px at the rim', 37: 'dark specks in the bright band'}), beetle=([1.5, 3, 1.5, 3, 3, 1, 1, 2.5, 1.5, 1.5, 3, 2.5, 3, 2.5, 3, 1.5, 1, 1, 3, 2],
    {11: 'dim greenish patch in the dark', 7: 'dark px beside the glint', 13: 'dark px beside the glint', 5: 'dark ring and px in the glint', 6: 'flat green film over the skin', 8: 'magenta px in the glint', 16: 'red px in the glint'}))
if __name__ == '__main__':
    W = sys.argv[1]; k = json.load(open(OUT / 'blind' / W / 'key.json')); m, F = M[W]; T = {}
    for i, (p, a) in enumerate(k['shown']): T.setdefault(p, {})[a] = (m[i], i)
    for kind in ('thirteen', 'changed'):
        P = [p for p in sorted(T) if k['places'][p][2] == kind]
        if P: d = [T[p][1][0] - T[p][0][0] for p in P]; print(W, kind, len(P), 'places: form better %d, the same %d, worse %d' % (sum(x > 0 for x in d), sum(x == 0 for x in d), sum(x < 0 for x in d)), [(k['places'][p][:2], x) for p, x in zip(P, d) if x <= 0])
    print('  faults named:', [('form' if k['shown'][i][1] else 'today', i, k['places'][k['shown'][i][0]][:2], t) for i, t in F.items()])
