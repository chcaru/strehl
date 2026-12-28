"""The folder of the file with both changes: python -B both_pack.py disc | files

disc:  choose.LAST, the newer final's light in a disc of 5 px, into the finished picture as in the third candidate. Kept: out/finished-both.npy.
files: the TIFF and the two JPGs by the finish's own `save`, over the newer final's file for what lies beyond the photograph; and the made-file."""
from both_check import *                                                        # noqa: F403
from disc import files
from pack import form, sha
import shutil
import subprocess
from both import NOGRID, NOGRID_TIF
from choose import CARRY, GIVE_WAY, REFUSED
TO, NAME, WAS = G / 'both', 'green-scarab-a2-no-grid-and-mended-CANDIDATE', G / 'candidate-3'


def disc():
    old, new = file('newer'), np.array(file('both-before-disc'))
    x, y, r = LAST
    c = np.s_[y + Y - r - 1:y + Y + r + 2, x - r - 1:x + r + 2]
    i, j = np.ogrid[c]
    w = np.clip(r - np.hypot(i - y - Y, j - x), 0, 1)[..., None]
    new[c] = np.where(w > 0, np.rint(old[c] * w + new[c] * (1 - w)), new[c]).astype(np.uint16)
    np.save(OUT / 'finished-both.npy', new)
    print('px that the disc moves', int((new[c] != file('both-before-disc')[c]).any(-1).sum()))


def made():
    with tifffile.TiffFile(FINAL) as t:
        icc, whole = t.pages[0].tags['InterColorProfile'].value, t.asarray()
    new = file('both')
    h, w = new.shape[:2]
    outside = [bool((whole[:, :X] == whole[0, 0]).all()), bool((whole[:, X + w:] == whole[0, 0]).all()), whole.shape, new.shape]
    whole[:h, X:X + w] = new
    TO.mkdir(exist_ok=True)
    for end, f in files(whole, icc, G / 'tmp/both').items():
        shutil.copyfile(f, TO / f'{NAME}{end}')
    shutil.rmtree(G / 'tmp/both')
    print('beside the photograph one colour', outside, '; the file read again is what was made:', bool((tifffile.imread(TO / f'{NAME}.tif') == whole).all()))
    del whole
    a, b = form(TO / f'{NAME}.tif'), form(FINAL)
    print('form', a, '; other than the newer final\'s in', [k for k in a if a[k] != b[k]])
    was = json.loads((WAS / 'green-scarab-a2-mended-CANDIDATE.tif.made.json').read_text('utf-8'))
    grid, _, _, rows = touched()
    n, lab, box, _ = cv2.connectedComponentsWithStats(cv2.dilate(grid.astype(np.uint8), np.ones((9, 9), np.uint8)))
    places = [{'x': int(x), 'y': int(y - Y), 'wide': int(w_), 'high': int(h_), 'px': int((grid & (lab == i + 1))[y:y + h_, x:x + w_].sum())} for i, (x, y, w_, h_, _) in enumerate(box[1:])]
    tree = subprocess.run(['git', '-C', str(HERE), 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip()
    ten = [q for v in HOLD.values() for q in v if q not in OWN] + [LAST]
    mends = [{k: v for k, v in m.items()} for m in was['mends']]
    record = {'what': 'the newer final of the green scarab with two changes: without the fine grid at 26 places, and with 197 torn glints and roots of hairs mended; the finish green-scarab-a2, only its last row run again',
              'marks': ['for this photograph only', 'not timed', 'not cleared'], 'places': 'x, y in px of the upright merge; in the file x is 44 more and y is 181 less',
              'files': {p.name: sha(p) for p in sorted(TO.iterdir()) if p.name.startswith(NAME) and p.suffix in ('.tif', '.jpg')},
              'the two masters it rests on': {'the merge of the newer final, a mix': sha(MIX / 'master.tiff'), 'the merge without the grid': sha(NOGRID / 'merge/master.tiff')},
              'made of': {'the newer final': sha(FINAL), 'the candidate without the grid': sha(NOGRID_TIF), 'the third candidate with mends': sha(WAS / 'green-scarab-a2-mended-CANDIDATE.tif'),
                          'the answers to the finish': sha(WORDS), 'the program strehl': sha(os.environ['BENCH_PROGRAM']), 'mends.npz of the third candidate': sha(WAS / 'mends.npz')},
              'scripts': f'experiments/quality-fixes-2026-12-18/qf-mends at {tree}: both.py grid, light, lay; both_pack.py disc, files',
              'how': 'into the light that the finish of the newer final reads last, first the px of the merge without the grid, then the mends over them; so the outline and the wide level of light are the newer final\'s',
              'change one, the grid': {'places': places, 'specks kept by hand by the lane before: x, y, px, the share left, why': [[q[0] - X, q[1] - Y, *q[2:]] for q in SPECKS],
                                       'discs kept by hand for this file: x, y, px, why': GIVE_WAY},
              'change two, the mends': {'switches': was['switches of the mends'], 'switches of the layer over the glints': was['switches of the layer over the glints'], 'held back by hand, x, y, px': HOLD, 'held back last, in the finished picture': LAST,
                                        'the ten discs': ten, 'the four of the first round': OWN, 'carried on by hand': {f'{x},{y}': v for (x, y), v in CARRY.items()}, 'refused': was['refused'], 'mends': mends}}
    (TO / f'{NAME}.tif.made.json').write_text(json.dumps(record, indent=1, default=int), 'utf-8')
    for p in sorted(TO.iterdir()):
        print(p, p.stat().st_size, sha(p))


if __name__ == '__main__':
    {'disc': disc, 'files': made}[sys.argv[1]]()
