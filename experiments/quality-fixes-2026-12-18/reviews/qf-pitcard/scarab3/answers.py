import json, hashlib
t = """33 A scale whole, violet line there|23 - same|27 - same|42 A arc and pale scale there|7 B glint whole|54 B pale scale's form, orange line|44 B arc there|56 - same|1 A glint whole|37 B no yellow stain
51 A a little more drawing|34 B colour and grain of the skin|45 - both ring the small glint|12 - same|26 - same|39 A no comb of lines|15 A no stripe at the bottom|8 A glint not frayed|21 B glint whole|28 - same
55 A pale scale bright|4 A glint whole|58 A glint whole|11 - both torn|52 A no ring|24 B both glints whole|32 B hairs whole|57 A arc there|60 B arc there|50 - same|13 - same|30 A no holes, dark between
6 B three glints whole|46 A no holes|41 A dots have their colour|25 A no notch|43 A fewer lines by the glint|49 B arc and green mark there|19 A glint whole|18 - same|40 B faint dots there, a comb at the edge|5 B glint whole|9 - same|10 B glint whole
29 B blue skin and grain|47 B skin drawn|35 B less spread, no black specks|3 - same|16 A glint whole|20 - same|14 A no red edge|2 A glint whole|36 A less yellow stain, blue scale|59 A glints whole|53 B grain there|48 B glint whole
22 - same|31 A scales drawn|61 - same|17 B no black specks|38 - the shot is out of focus here, no judge; B has more drawing|62 - same"""
r = {}
for e in t.replace('\n', '|').split('|'): n, a, w = e.split(' ', 2); r[n] = [a, w]
assert len(r) == 62, len(r); b = json.dumps(r, indent=0).encode(); open('answers.json', 'wb').write(b); print(hashlib.sha256(b).hexdigest())
