import json, hashlib
t = """65 B detail in the dull band, no flat patch|4 A scratches there|73 - black|18 A dark corner clean, no blue haze|81 - same|11 B no purple haze, vein whole
52 - same|70 - same|47 - same|74 B faint marks by the rim|30 A fine grain there|16 A wing grain there, no blocky disc|17 B dark gap true, hairs there|27 - black|23 - black
9 - both hazed|14 A line and colour there|48 - too dark|59 A small spot whole|53 A bristles by the edge there|77 B blue seam there|8 B hair whole|19 - same|3 B colour nearer, still poor in both
58 B glint whole, seam there|51 A edge of the leg there|57 - same|37 B grain there|56 A pale scale there|22 - same|76 A brown texture there|66 B glint whole|29 B no hard step round the glint|28 - same|79 - black
67 A small scales there|49 A less fog, fog in both|40 A no hole by the glint|34 A grain there|45 - same|31 A line there|1 B grain there, no flat disc|24 - same|10 A wing detail there, but a green blob comes with it
32 A faint light there|7 A speck cloud and vein there, green haze comes with it|43 - same|78 A no smear, no hole|46 B grain at the top right|55 - both lost the faint dots|71 - same|68 A no yellow patches|72 - black
50 B less red false colour|15 A vein whole|42 - same|26 - same|36 B haze gone, grain there|75 B thread there, no yellow disc|6 A wing grain there|35 B vein there|62 A blue seam there|44 A grain there|38 B bristles there
13 A less blocky|69 - same|60 B faint marks there|5 B hair end sharp|21 - same|61 A green scales there|80 - same|33 B grain and true colour|64 B green scale there|25 A hair end sharp|20 - same|2 B fewer patches
63 A pale scale there, no checks|12 B less red cast|41 B grain there|54 - same fog in both|39 B specks and mark there"""
r = {}
for e in t.replace('\n', '|').split('|'):
    n, a, w = e.split(' ', 2); r[n] = [a, w]
assert len(r) == 81, len(r)
b = json.dumps(r, indent=0).encode(); open('answers.json', 'wb').write(b); print(hashlib.sha256(b).hexdigest())
