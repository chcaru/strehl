"""The list of faults as a table: class, place, size, light. Places by eye (both passes, plants struck out); light read from the export.

    python faults.py <second-key.json> <out csv>
"""
import csv
import json
import pathlib
import re
import sys

import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import view as V  # noqa: E402

A = {  # class: (known or new, size in px, places)
    'haze beside bright things': ('new', 100, '2230,1250 1990,1150 2160,1520 3400,4900 3450,5000 2920,4220 3070,4680 3745,4315 3830,3340 3700,3980 1390,3050 880,2645 '
                                              '1940,2150 3096,5140 440,200 590,5750 710,5760 4735,2060 4290,2160 1970,2130 5170,2790 4350,3430 4500,3690 6170,2660 3790,5620 3075,5140 1950,6290 2850,4300'),
    'dark ring and ripples round a dot or glint': ('new', 10, '4893,1312 5264,1354 5286,1356 5243,1461 5373,537 4987,398 5875,622 8045,786 3363,2341 3508,2100 3988,2162 7275,1770 7288,1807 '
                                                             '6590,5436 2665,5486 4070,1008 4736,909 8066,1254 8088,820 5940,747 6343,775 441,1475 166,1494 4460,2095 4287,2259 4545,2048 1208,2135 6202,2030 '
                                                             '6377,2000 6858,2056 6933,2036 5405,1941 5460,1642 4205,3061 4502,2710 4581,2768 5280,2867 5191,2621 4948,2459 6022,2880 6238,2702 6193,3117 '
                                                             '4594,3697 4235,3725 4499,3901 5381,3585 5374,3963 4872,3257 5797,3777 6277,3766 4122,4031 4188,4725 4213,4795 6283,4533 5891,4326 5870,4735 '
                                                             '7860,335 5452,4172 5179,4819 5502,5487 6205,5501 6263,5518 6786,5082 6730,5403 5015,6233 5255,6303 5730,6054 5880,5996 6635,5727 7985,5697 7922,667 '
                                                             '2142,1118 1978,1182 2300,1050 2368,4823 2278,5043 313,2910 1288,3648 2634,2842 2717,3140 2875,2442'),
    'glint with cut, stepped sides': ('new', 25, '1912,6262 385,2280 40,2320'),
    'glint broken into red and blue': ('new', 20, '8045,786'),
    'out-of-focus blob at the head\'s front': ('new', 70, '8425,1985 8440,2090 8420,2290'),
    'antenna soft': ('new', 200, '8620,4050 8600,4200 8690,5000 8690,5380 7700,100'),
    'soft smooth patch inside sharp skin': ('new', 50, '1940,2956 910,3146 340,4380 2056,1790 3825,4255 3610,4265 2249,5375 5530,4472 1800,4285 1080,2230 2640,5955'),
    'veil at a depth step': ('new', 80, '3480,420 1250,640 8130,3450 8060,1375 7050,762 2660,1550 8480,3460 6850,1000 7050,4560'),
    'broken fragments': ('new', 25, '1180,655 1045,655 1125,665 7960,2465 2660,5475 3133,4655 3338,4868'),
    'lone dot': ('new', 3, '1966,370 2148,22 6286,373 6482,276 6664,555 9140,3386 7377,4506 7896,5301 8340,5388 8436,5020 9050,5107 9025,5576 6270,6060 3596,2410 7727,3498 8568,5877'),
    'pale out-of-focus thing on the ground': ('new', 60, '4540,122 7915,748 6615,830 8230,5650 8370,5625 8485,5930 8526,6005'),
    'dashed line of a hot sensor site': ('known', 3, '9345,1127 1357,4950 2530,1215 230,3213 230,5178 2010,4405 2495,4660 9400,5550 6055,3515 4310,2540 1805,4330'),
    'ground key cutting skin to black': ('known', 150, '1980,2750 1310,2640 1330,2985 1000,3170 550,3120 2000,3200 2025,4460 3220,4800 300,3700'),
    'dark line, violet patch or red line at the rim and flakes': ('known', 20, '2045,1145 2090,1475 3280,5000 3260,5170'),
    'blob at the head\'s front, known': ('known', 150, '8570,2480'),
}
if __name__ == '__main__':
    a = np.load(V.W / 'work' / 'hdr.npy', mmap_mode='r')
    key = json.load(open(sys.argv[1]))
    n = {}
    with open(sys.argv[2], 'w', newline='', encoding='utf8') as f:
        w = csv.writer(f)
        w.writerow(['class', 'known_or_new', 'x', 'y', 'about_px', 'median_nits', 'brightest_nits'])
        for k, (o, s, p) in A.items():
            for q in p.split():
                x, y = (int(v) for v in q.split(','))
                assert not any(abs(x - e[1]) < 16 and abs(y - e[2]) < 16 for e in key), q
                h = max(s // 2, 5)
                l = np.asarray(a[max(y - h, 0):y + h + 1, max(x - h, 0):x + h + 1]) @ V.LUM
                w.writerow([k, o, x, y, s, '%.3g' % np.median(l), '%.3g' % l.max()])
                n[o, k] = n.get((o, k), 0) + 1
    for k, v in n.items():
        print(*k, v)
    print('new', sum(v for k, v in n.items() if k[0] == 'new'), 'known', sum(v for k, v in n.items() if k[0] == 'known'))
