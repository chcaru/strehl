"""The answers to what `remake` asked about the trial mix, each looked at on its sheets, written as finish-trial.py reads them: python -B answers.py <out.json>"""
import json, pathlib, sys                                                       # noqa: E401
HAIR, RIM, GAP = 'dim haze round a fine hair, outside the chosen outline; the hair itself stays', 'dim haze round specks on the rim, which ends in an arc on the ground; the specks stay', 'dim haze in a gap between parts, over the black ground; the parts stay'
let = {'crumb 1666,4567': 'a pale group of the animal; the chosen picture and the last finish show it whole', 'outline 4472,6888': 'a pale crook with an edge of its own, let in by the last finish too',
       'outline 1886,2447': 'specks with an edge of their own, let in by the last finish too'}
take = {'outline 4681,5091': 'a soft yellow spur on the rim: blur, no part of the animal; the last finish cut it too', 'outline 2859,8840': 'a brown smear with one speck past the edge of the wing case, over the ground',
        'outline 2825,8739': GAP, 'outline 1805,2790': GAP, 'outline 4189,6041': GAP, 'outline 4119,7920': GAP, 'outline 1958,7225': GAP, 'outline 1735,4827': GAP, 'outline 1548,6784': GAP, 'outline 1504,2939': GAP}
take |= {f'outline {p}': HAIR for p in ('1705,3469', '1740,3215', '1749,3197', '1776,3023', '1750,3127', '2400,1836', '1757,3148', '1696,3854', '1729,3147', '1690,3826')}
take |= {f'outline {p}': RIM for p in ('4254,6873', '4393,6778', '4859,6426', '4803,6501', '4331,6954', '1682,4055', '1752,6448')}
pathlib.Path(sys.argv[1]).write_text(json.dumps({'let': let, 'take': take}, indent=1), 'utf-8'); print(len(let), 'let,', len(take), 'taken')
