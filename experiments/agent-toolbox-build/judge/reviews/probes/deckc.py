import sys, pathlib, io, contextlib, shutil
import numpy as np, cv2, tifffile
from bench import judge
R = pathlib.Path('G:/strehl-work/tb-review-judge'); W = 'G:/strehl-work/qf-pitcard/whole/'; S = 'G:/strehl-work/tb3-window/store3/'
sc = [S+'scarab', S+'300be2a2eb35247acef07706', S+'0d51e8906c6fe35784abf9c0']
which = sys.argv[1]
if which == 'n3':                                     # grain where the animal is dark and plain
    p = np.load(R/'tmp/plain.npy').astype(np.uint8); m = np.zeros((9504//8, 6336//8), np.uint8) if p.shape[0] > p.shape[1] else np.zeros((6336//8, 9504//8), np.uint8)
    q = p.repeat(5,0).repeat(5,1); m[:q.shape[0], :q.shape[1]] = q; m = cv2.dilate(m, np.ones((3,3), np.uint8)).astype(np.float32)
    a = dict(pictures={'the first': W+'scarab-unset', 'the second': W+'scarab-cure3'}, shots=sc, settings={'exposure': .5}, animal=m, checks=12, many={'by lot': 10, 'largest': 0, 'flat dark': 0, 'the ground': 0, 'outside': 0})
else:                                                 # the beetle, its drawing finer than 6 px 1.10 times as strong
    f = R/'m/strong'; f.mkdir(); shutil.copyfile(W+'beetle-unset/master.tiff', f/'master.tiff'); x = tifffile.memmap(f/'master.tiff', mode='r+'); s = tifffile.memmap(W+'beetle-unset/master.tiff', mode='r')
    for y in range(0, len(x), 512):
        t = max(y-40, 0); z = np.array(s[t:y+552], np.float32); lo = cv2.GaussianBlur(z, (0,0), 6); x[y:y+512] = np.where(z > 0, np.maximum(lo + np.float32(1.10)*(z-lo), 0), z)[y-t:y-t+512]
    x.flush(); del x
    a = dict(pictures={'the first': W+'beetle-unset', 'the second': f}, shots=[S+'beetle'])
with contextlib.redirect_stdout(io.StringIO()) as o: d = judge(R/'d'/which, **a)
(R/f'{which}-made.txt').write_text(o.getvalue(), 'utf-8'); k = [q['check'] for q in d._open()[0]['rows'] if q['n']]
print(which, d.cards, {c: k.count(c) for c in set(k)})
