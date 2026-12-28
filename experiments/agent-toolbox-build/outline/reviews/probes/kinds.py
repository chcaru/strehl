import json, collections
# my own eye on the sheets tiles-*.png, piece by piece, numbered from the largest
K = {'scarab': {
 'a rim of glow taken in': '1 9 10 17 19 23 32 39 41 45 52 55 57 60 62 67 70 76 82 84 88 92 93 99 101 105 106 107 108 111 117 120 123 124 130 131 133 136 137 139 140 144 145',
 'ground between hairs, claws or legs taken in': '0 5 40 44 50 61 69 72 73 78 83 89 97 100 102 104 109 112 113 114 116 119 122 126 127 128 138 141 148',
 'a blurred thing beside the animal taken in': '2 3 8 11 18 20 26 37 48 54 94 121 142',
 'loose specks at dark skin taken in': '12 49 58 79 110 115 125 129 146 147',
 'a bite out of plain skin': '7 13 22 27 28 29 31 42 43 46 53 66 81 85 86 87 95 132 135',
 'dim blurred skin at the edge left out': '4 6 14 15 21 24 30 33 34 36 38 51 59 64 65 68 90 96 118',
 'glow or blur that the chosen outline holds, left out': '16 25 35 47 56 63 71 74 75 77 80 91 98 103 134 143'},
 'beetle': {
 'a line that a hand drew through black skin': '0 1 6 13 17 21 23 26 27 29 30 31 32 33 35 38 40 41 43 46 47 48 49 52 53 55 56 59 60 62 63 67 69 70 71 72 73 74 77 78 80 81 82 83 84 85 87 88 89 90 91 92 101 103 104 108 110 111 112 118 120 121 122 123 124 125 126 127 131 135 136 137 139 141 143 144 145 146 147 151 158 159 162 163 164 166 167 168 169 170 172 174 176 177 179 180 181 182 184 185 186 187 188 189 190 191 192 198 5 18',
 'a rim of glow taken in': '7 10 14 25 28 39 50 51 54 57 58 61 66 68 76 93 96 97 98 100 102 105 106 107 114 115 116 129 130 132 133 142 148 152 153 155 160 165 171 173 175 178 194 197',
 'a blurred thing beside the animal taken in': '4 8 9 12 37',
 'a bite out of plain skin': '19 22 24 45 64 95 113 119 128 138 149 156 193 196',
 'dim blurred skin at the edge left out': '2 3 11 15 16 20 34 36 42 44 65 75 79 86 94 99 109 117 134 140 150 154 157 161 183 195'}}
for n, k in K.items():
    R = sorted(json.load(open(f'line1-{n}-master.json')), key=lambda r: -r['px']); all_ = [int(i) for v in k.values() for i in v.split()]; assert sorted(all_) == list(range(len(R))), (set(range(len(R))) - set(all_), [i for i, c in collections.Counter(all_).items() if c > 1], len(R))
    print(n, len(R))
    for w, v in k.items(): q = [R[int(i)] for i in v.split()]; print(f"  {len(q):4} {sum(r['px'] for r in q):7,} px  largest {max(r['px'] for r in q):5}  named {sum(r['named'] for r in q):3}  beyond/missing {sum(r['kind']=='beyond' for r in q)}/{sum(r['kind']=='missing' for r in q)}  {w}")
json.dump(K, open('kinds.json', 'w'))
