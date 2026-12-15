"""Lane site-sdr round 2: arms of the round-2 script for the six pairs (the round-1 pairs album and its
scratch history, unchanged), one built with the default linear-light resize and one with
PHOTOS_SDR_LINEAR=off. The ALBUMS block is taken from round 1's pairs arm.

  python make_resize_arms.py <round-2 build_photos.py>
"""
import shutil
import sys
from pathlib import Path

S = Path(r'C:\strehl-scratch\impl\site-sdr')
new = Path(sys.argv[1]).read_text(encoding='utf-8')
old = (S / 'repo-new-p' / 'tools' / 'photos' / 'build_photos.py').read_text(encoding='utf-8')


def albums(text):
    a = text.index('ALBUMS: list[Album] = [')
    return a, text.index('\n]\n', a) + 3


oa, ob = albums(old)
na, nb = albums(new)
script = new[:na] + old[oa:ob] + new[nb:]
for arm in ('repo-new-lin', 'repo-new-off'):
    a = S / 'round2' / arm
    if a.exists():
        shutil.rmtree(a)
    (a / 'tools' / 'photos').mkdir(parents=True)
    (a / 'app' / 'src' / 'data').mkdir(parents=True)
    (a / 'tools' / 'photos' / 'build_photos.py').write_text(script, encoding='utf-8')
    shutil.copyfile(Path(sys.argv[1]).with_name('excluded-photos.json'), a / 'tools' / 'photos' / 'excluded-photos.json')
    shutil.copyfile(S / 'round2' / 'photos-7b211ee2.json', a / 'app' / 'src' / 'data' / 'photos.json')
    print(arm, 'written')
