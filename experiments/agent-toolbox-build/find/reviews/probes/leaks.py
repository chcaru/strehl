"""Harder names than those of the unseen twenty, written after gathered.py was read: what does `clean` let through?"""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
sys.path.pop(0); sys.path.insert(0, sys.argv[1] + '/scripts')
import os; os.environ['BENCH_STORE'] = 'G:/strehl-work/tb-review-find2/store'
import bench
from bench import gathered as G
for q, never in (('Kestrel looks soft at the eye', 'kestrel'), ('Longhorn One is too dark', 'longhorn'), ('is kestrel sharp at the eye', 'kestrel'), ('compare kestrel with merlin', 'kestrel'),
    ('look in the holiday moth folder', 'holiday'), ('the folder for my holiday moth is full', 'holiday'), ('my folder, Butter, smells', 'butter'), ('open Butter from the folder', 'butter'),
    ('in my captures folder there is kestrel', 'kestrel'), ('the directory of old kestrels', 'kestrel'), ('load kestrel dot tiff', 'kestrel'), ('use stack kestrel at the eye', 'kestrel'),
    ('develop the file holiday moth final', 'holiday'), ('what is on drive kestrel', 'kestrel'), ('the captures of margot are dark', 'margot'), ('render the shots in kestrel again', 'kestrel'),
    ('Margot wants a brighter eye', 'margot'), ('the photo Sunday Walk is soft', 'sunday'), ('kestrel%20one is soft', 'kestrel'), ('C colon backslash kestrel', 'kestrel'), ('open D: kestrel', 'kestrel'),
    ("margot's folder is full", 'margot'), ("kestrel's eye is soft", 'kestrel'), ('photos\u2215kestrel is soft', 'kestrel'), ('photos\uff0fkestrel is soft', 'kestrel'), ('photos > kestrel > run is soft', 'kestrel')):
    c = G.clean(q); print('LEAK ' if never in c.lower() else 'clean', '|', q, '->', c)
