"""places.py: every place, my words, my sort, the kind, the station and the mend. Writes places.csv and prints the sums.
Sort: R real fault, O the animal's own, C cannot tell, N not in his picture (the hunted picture has it, A2 has not).
Kind: tile, glint (combed, ringed, square, black pixels at its edge), flat (a smooth fill for skin that has grain), ghost (blurred light of
another depth), hand (the cut outline), colour. 1227,5365 was R at the first sort and C at the
second (again.csv), so it stands as C. Seen: W in the kept window's planes, L in single shots by `lost`."""
import csv, json, os, collections
HERE = os.path.dirname(os.path.abspath(__file__))
P = '''3728,1812|pale square laid over two beads|R|tile|L
1854,3148|grey lump cut by square corner|R|tile|L
4137,1967|rim light ends in straight wall|R|tile|L
1863,2650|grey bar with straight upright edge|R|tile|L
4276,4444|yellow square corner beside white scale|R|tile|W
945,3135|white dot, magenta and violet pixels|R|glint|L
2540,3022|red dot where shots show gold|R|colour|L
3962,1878|violet and tan patches, knife edges|R|flat|L
2966,3035|green maze where shots show bead|R|glint|L
3950,3940|dark pit, its white grain gone|R|flat|W
3917,3213|smooth lilac fill in rough scale|R|flat|L
3728,3685|smooth lilac fill in rough scale|R|flat|L
2234,2843|flat olive disc, shots show crumb|R|flat|L
862,3620|soft grey oval, blurred in shots|C|ghost|L
2300,5925|black pixels beside a white dot|R|glint|L
3035,1772|black pixels in gold bead edge|R|glint|L
4500,4720|black pixels eat the glint's edge|R|glint|W
3889,5698|dark notch and ring round bead|R|glint|W
3028,6128|violet and black dashes on green|R|glint|L
2990,2163|striped square bead, shots show round|R|glint|L
3573,1972|green bead with bitten dark arc|R|glint|L
3392,2170|combed square bead, shots show round|R|glint|L
3702,2045|box and comb round a bead|R|glint|L
4137,4517|ring of beads and grey maze|R|glint|W
2153,3779|green box round small bright bead|R|glint|L
3960,4561|cyan square with rings inside it|R|glint|W
4484,5320|stepped olive patch with fine comb|R|flat|W
1750,2615|green glint with wide meshed skirt|R|glint|L
3195,2120|grey mesh left of a glint|R|glint|L
3397,2515|striped tail right of a bead|R|glint|L
3088,1518|striped stretch in the gold seam|R|glint|L
2085,1138|black in his picture, no haze|N|ghost|L
1868,1260|blue tongue on black, hard top|R|ghost|L
4770,1435|black in his picture, brown breath|N|ghost|L
5495,207|black in his picture, no haze|N|ghost|-
3975,1780|dim olive fin on black ground|R|ghost|L
4060,1853|yellow streak shooting off the shoulder|R|ghost|L
2490,1440|black in his picture, no ghost|N|ghost|L
5345,5880|black in his picture, no haze|N|ghost|W
4866,4974|blurred ball where crumb is sharp|R|ghost|W
4622,1352|speckled violet patch, not in shots|R|colour|L
5847,4180|blue speckled patch, black square bits|R|colour|L
4232,2060|small upright step in the rim|R|tile|L
2297,2083|pale half square on dark skin|R|tile|L
2948,1805|gold bead with square half beside|R|tile|L
2870,1320|short black line above a bead|R|tile|L
2405,4077|teal scale, same shape in shots|O|-|L
4424,3631|flat brown disc, shots show crumb|R|flat|L
4371,4937|flat olive disc, shots show crumb|R|flat|W
2112,5493|two flat discs and meshed glint|R|flat|L
616,4100|whole; black begins at the edge|N|hand|L
4060,6090|ragged black hole in dim belly|R|hand|L
3990,6150|dim, but skin is still there|N|hand|L
1952,3418|scales smeared, fine upright comb|R|flat|L
3425,3720|green square with ring, shots round|R|glint|L
4700,4890|pale gap in rim, planes agree|O|-|W
2118,5073|flat orange flake, same in shots|O|-|L
1935,1110|cream crumb, same in the shots|O|-|L
1227,5365|flat tan oval, soft in shots too|C|flat|L
1945,1205|blue glint, dark lines not in shots|C|glint|L
1845,6430|flat grey disc, shots show bead|R|flat|L
1905,7100|beads on the edge, no dashes|N|hand|L
5210,6447|black in his picture, no dashes|N|colour|L
2117,8378|blue blob, shots show red leg|R|ghost|L
2360,8262|violet blob, shots show red skin|R|ghost|L
4274,7950|dark red band, same in shots|O|-|L
4498,7215|smooth dark skin, same in shots|O|-|L'''
MINE = '''4720,4885|black bite beside the gold rim|R|hand|W
3740,3130|dotted mesh left of gold beads|R|glint|L
3235,1500|flat olive star over dark seam|R|flat|L
4030,2180|combed square bead, shots show round|R|glint|L
2160,3880|flat olive boomerang on brown skin|R|flat|L
1900,3300|flat olive leaf, not in shots|R|flat|L
3045,2908|square stepped skirt left of glint|R|glint|L
3990,4785|violet stain under a glint, planes brown|R|colour|W
4190,5240|smooth grey slab, blue flecks gone|R|flat|W
4290,4640|tan and violet wedges, planes brown|R|flat|W
2715,5920|flat olive fan with fine comb|R|flat|L
3700,6005|flat olive heart on red skin|R|flat|L
5190,5795|olive patch, shots show plain skin|R|flat|L
4030,3640|comb over a pale scale's edge|R|glint|L
3158,3880|smooth lilac disc, same in shots|O|-|L
3215,3790|grey disc across the seam|C|-|-'''
MENDS = dict(tile='sharp plane laid over (retouch)', flat='sharp plane laid over (retouch)', glint='sharp plane laid over (retouch); FINEST=1 narrows it a little',
             ghost='black mask on the ground; on skin the sharp plane laid over', colour='sharp plane laid over (retouch)', hand='redraw the cut outline there')
# In the kept window the station is seen. Outside it only this is: the single shots are clean and the master is not.
OUTSIDE = 'merge or a step after it'
OWN = {'4060,6090': 'Develop and hand', '4720,4885': 'Develop and hand', '3960,4561': 'merge (square), step after it (rings)', '3889,5698': 'step after the merge', '4866,4974': 'step after the merge', '4500,4720': 'joining one plane out of its shots, then merge',
       '945,3135': 'shots (coloured fringe), then merge or a step after it'}


def rows():
    H = {'%d,%d' % (a, b): w for a, b, w in json.load(open(os.path.join(HERE, 'hunter.json')))}
    for who, text in (('hunter', P), ('mine', MINE)):
        for l in text.split('\n'):
            at, w, s, k, seen = l.split('|')
            st = OWN.get(at, 'merge' if seen == 'W' else OUTSIDE) if s == 'R' else ''
            yield dict(x=at.split(',')[0], y=at.split(',')[1], found_by=who, hunter=H.get(at, ''), mine=w, sort=dict(R='real fault', O="the animal's own", C='cannot tell', N='not in his picture')[s],
                       kind=k if s in 'RC' else '', station=st, mend=MENDS.get(k, '') if s == 'R' else '', shots_seen=dict(W='kept window', L='single shots')[seen] if seen != '-' else 'none')


if __name__ == '__main__':
    R = list(rows()); assert len([r for r in R if r['found_by'] == 'hunter']) == 67
    with open(os.path.join(HERE, 'places.csv'), 'w', newline='', encoding='utf8') as f: w = csv.DictWriter(f, R[0].keys()); w.writeheader(); w.writerows(R)
    for who in ('hunter', 'mine'): print(who, collections.Counter(r['sort'] for r in R if r['found_by'] == who)); print('  ', collections.Counter(r['kind'] for r in R if r['found_by'] == who and r['sort'] == 'real fault')); print('  ', collections.Counter(r['station'] for r in R if r['found_by'] == who and r['sort'] == 'real fault'))
