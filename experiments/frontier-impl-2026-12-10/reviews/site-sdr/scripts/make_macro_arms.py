"""Two scratch arms of the site's build, unchanged scripts (old 7b211ee2, new 4488f3ca), for the macro album.

Each arm is a fake repository root holding the script, its excluded list and a copy of the committed
manifest, so the build's manifest write lands in scratch. Writes only under review-site.
"""
import shutil
from pathlib import Path

R = Path(r'C:\strehl-scratch\impl\review-site')
for label, wt in (('old', 'review-site-old'), ('new', 'review-site')):
    src = Path(r'C:\strehl-scratch\impl\wt') / wt
    arm = R / f'macro-{label}'
    (arm / 'tools' / 'photos').mkdir(parents=True)
    (arm / 'app' / 'src' / 'data').mkdir(parents=True)
    for name in ('build_photos.py', 'excluded-photos.json'):
        shutil.copyfile(src / 'tools' / 'photos' / name, arm / 'tools' / 'photos' / name)
    shutil.copyfile(src / 'app' / 'src' / 'data' / 'photos.json', arm / 'app' / 'src' / 'data' / 'photos.json')
    print(arm)
