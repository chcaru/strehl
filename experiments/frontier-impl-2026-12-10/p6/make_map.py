"""Write the ILCE-7CR filled-sites profile map from the border-4 measurement of the kept ISO 100 flats."""
import json
import sys

src, out = sys.argv[1], sys.argv[2]
d = json.load(open(src))
a, b = d['sets']
assert a['filled sensor rows'] == b['filled sensor rows']
assert a['measured sensor rows (blue)'] == b['measured sensor rows (blue)']
rows = a['filled sensor rows']
x0, y0, w, h = d['geometry']['active_area']
doc = {
    'model': 'ILCE-7CR',
    'filled_sites': {
        'colour': 'B',
        'coordinates': 'sensor rows: rows of the decoder\'s full buffer (strehl-raw buffer rows; rawpy raw_image rows, top margin 0); '
                       'the active area is [x, y, width, height] in the same buffer; a frame whose active area differs is not mapped',
        'buffer': d['geometry']['buffer'],
        'active_area': [x0, y0, w, h],
        'measured_rows': a['measured sensor rows (blue)'],
        'rows': '@ROWS@',
        'variance_factor': 0.59,
        'read_variance_factor': 0.79,
        'neighbour_correlation': {
            'blue_along_row': [0.130, 0.114],
            'blue_across_rows': [0.165],
            'green_beside': 0.123,
            'green_above_below': 0.093,
        },
        'measurement': {
            'date': '2026-12-10',
            'rule': 'a blue row is filled when its temporal variance over level, from disjoint pairs of frames of one '
                    'exposure, is under 0.80 of the running median of its 19 neighbouring blue rows '
                    '(experiments/frontier-2026-12-10/exposure/pdaf_rows.py; re-implemented in '
                    'experiments/frontier-impl-2026-12-10/p6/filled_sites.py)',
            'border': 4,
            'frames': 'flat-iso100: 12 single RAWs of a lit, fully defocused field, ISO 100, 0.8 s and 3.2 s, 3 pairs each '
                      '(capture stack-1796895967525-8919); the two exposures give the same rows',
            'agrees_with': 'the 514 rows of pdaf-rows.json (seven flat sets, ISO 100 to 3200, sensor rows 101 to 6275), exactly',
            'variance_factor': 'a filled site\'s photon variance over a plain blue site\'s: e^2 over the fitted line, pooled, '
                               '0.578 (0.8 s) and 0.590 (3.2 s) on these flats; 0.592 to 0.594 per pixel-shift member on a still '
                               'four-shot picture (stillD-100-3.2, 15 pairs a member); 0.585 to 0.627 on the exposure ladder at 1 to '
                               '15 s (skirt-f8); photon-transfer slope ratio 0.2315 / 0.394 = 0.588 (pdaf-rows.json)',
            'read_variance_factor': 'the same ratio where read noise dominates, less certain: four-shot darks at ISO 100, '
                                    '2.5 s (dark4-iso100), one pair per member: 0.829, 0.823, 0.864, 0.823; the ladder\'s 0.004 s '
                                    'frames (about 1 DN): 0.750, 0.720, 0.730, 0.757; 0.79 is their mean',
            'neighbour_correlation': 'correlation of a filled site\'s temporal residual with its neighbours\', ISO 100, 3.2 s '
                                     '(pdaf-rows.json): blue two and four sites along the row, blue one blue row up or down, '
                                     'green beside, green above or below; plain blue rows read 0.000 to 0.010',
        },
    },
}
with open(out, 'w', encoding='utf-8', newline='\n') as f:
    text = json.dumps(doc, indent=1).replace('"@ROWS@"', '[' + ', '.join(str(r) for r in rows) + ']')
    f.write(text + '\n')
print(len(rows), doc['filled_sites']['measured_rows'])
