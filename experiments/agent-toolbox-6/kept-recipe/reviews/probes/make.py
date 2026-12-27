"""What Python does ONCE, at the end of the investigation: python -B make.py
It cuts the place out of three masters that exist, makes the glint mix's mask with the lane's own rule and hand list, and writes the
data that the engine is to apply by itself (engine.sh). It renders nothing. The masters are only read."""
import sys
sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard                                                                 # noqa: E402
memguard.limit(2.5)
import hashlib, json, pathlib, shutil                                           # noqa: E401,E402
import numpy as np, tifffile                                                    # noqa: E401,E402
HERE = pathlib.Path(__file__).resolve().parent
G = pathlib.Path('G:/strehl-work/tb-review-kept-recipe/probe')
sys.path[1:1] = [str(G), str(pathlib.Path('C:/strehl-scratch/impl/wt/tb-review-kept-recipe/scripts'))]
import hand_theirs as hand, mask_theirs as M                                    # noqa: E401,E402    the lane's rule and list, from its branch
from bench.history import _write_layer                                          # noqa: E402    the bench's own writer of a layer's file
CURE = pathlib.Path('G:/strehl-work/qf-pitcard/whole/scarab-cure3/master.tiff')
TRIAL = pathlib.Path('G:/strehl-work/qf-scarabglints/mixed-TRIAL-3/master.tiff')
ON = next(pathlib.Path('G:/strehl-work/qf-scarabglints/whole/green-scarab').glob('hand-*/master.tiff'))
Y, X, SIDE, R = 2816, 6528, 2048, M.REACH


def cut(file, more=0):
    return np.array(tifffile.memmap(file, mode='r')[Y - more:Y + SIDE + more, X - more:X + SIDE + more], np.float32)


def master(name, light):
    words = tifffile.TiffFile(CURE).pages[0].tags['ImageDescription'].value
    (G / name).unlink(missing_ok=True)
    tifffile.imwrite(G / name, light, photometric='rgb', description=words, metadata=None, rowsperstrip=256)


def layer(name, light, mask, size=(SIDE, SIDE), **more):
    """One kept recipe's develop part: settings that name one file of data by its fingerprint, and that file."""
    folder = G / name
    shutil.rmtree(folder, ignore_errors=True); (folder / 'data').mkdir(parents=True)
    _write_layer(folder / 'part', light, mask, (0, 0), size, 0, 'before')
    of = hashlib.sha256((folder / 'part').read_bytes()).hexdigest(); (folder / 'part').rename(folder / 'data' / of)
    settings = {'version': 3, 'layers': [{'id': '1', 'name': 'the dense glints of the one-exposure merge', 'sha256': of, 'curve': 'before', 'strength': 1.0,
                                          'marks': ['mixed'], 'owed': ['EXPERIMENT', 'NOT CLEARED', 'NOT TIMED', 'the mix of two merges by a mask: a trial, no owner has seen it']}]}
    (folder / 'settings.json').write_text(json.dumps(settings, indent=1), 'utf-8')
    return (folder / 'data' / of).stat().st_size


on, cure, trial = cut(ON, R), cut(CURE, R), cut(TRIAL)
s = np.s_[R:-R, R:-R]
m = M.rule(on, cure)[s]
i, j = np.mgrid[Y:Y + SIDE, X:X + SIDE]
m = hand.less(m, i, 9503 - j, hand.HELD)                                        # upright x is the file's row, upright y runs against its column
on, cure = on[s], cure[s]
mix = np.where((m > 0)[..., None], M.mix(on, cure, m), cure)
print(f'line 0: values of my mix that are not the trial\'s, bit for bit: {int((mix != trial).sum())} of {mix.size}, the most {np.abs(mix - trial).max():.2e}')
print(f'mask: {int((m > 0).sum())} px touched, {(m > 0).mean():.2%} of the cut; the two masters differ under it by up to {np.abs(on - cure)[m > 0].max():.2f}, the light there goes to {on[m > 0].max():.2f}')
master('cure.tiff', cure); master('trial.tiff', trial)
np.save(G / 'mask.npy', m)
print('the data file:', layer('kept', on, m), 'bytes')
layer('kept-moved', np.roll(on, 8, 1), np.roll(m, 8, 1))
layer('kept-brighter', on * 1.01, m)
layer('kept-other-size', on, m, size=(SIDE + 256, SIDE))
whole = layer('kept-missing', on, m); next((G / 'kept-missing/data').iterdir()).unlink()
layer('kept-one-byte', on, m); f = next((G / 'kept-one-byte/data').iterdir()); b = bytearray(f.read_bytes()); b[len(b) // 2] ^= 1; f.write_bytes(b)
(G / 'plain.json').write_text('{"version": 1}', 'utf-8')
