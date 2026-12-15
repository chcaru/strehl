"""Round 2 review: can a file be replaced by rename (as Strehl saves projects.json: temporary file, then
std::fs::rename) while Python holds it open for reading (as build_photos.strehl_history does)? Scratch only.

  python r2_sharing.py
"""
import os
d = r'C:\strehl-scratch\impl\review-site\r2\sharetest'
os.makedirs(d, exist_ok=True)
a, b = os.path.join(d, 'projects.json'), os.path.join(d, 'projects.json.tmp')
open(a, 'w').write('old')
open(b, 'w').write('new')
with open(a, 'r', encoding='utf-8') as held:
    try:
        os.replace(b, a)
        print('rename over a file open for reading: succeeded')
    except OSError as e:
        print('rename over a file open for reading: FAILED', e)
os.replace(b, a)
print('after the reader closed: succeeded, content', open(a).read())
