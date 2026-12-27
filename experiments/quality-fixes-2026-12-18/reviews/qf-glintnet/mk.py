import json,hashlib
a={n:'alike' for n in range(1,49)}
a.update({3:'B: A has faint upright lines in the brown above the glint',6:'A: B has a false grey light',7:'A: B is blurred',
9:'A: B has faint upright lines beside the lower glint',12:'A: B has lines one px on, one px off round the glint',13:'B: A has a false light',
15:'A: B has grain in the dark that A has not; form alike',16:'B: A has upright lines beside the glints',17:'A: B is blurred',23:'A: B has a false light',
24:'A: B has a faint net in the brown at the left',26:'B: A has a clear net of dots right of and below the glint',28:'B: A has a small patch of net at the right',
34:'B: A has lines at the rim of the yellow glow',35:'B: A is blurred',36:'B: A has a false light',39:'B: A has upright lines right of the glint',
41:'B: A is blurred',42:'A: B has lines in the glow at the right edge',43:'A: B has lines at the rim of the glow and below it'})
json.dump({str(k):v for k,v in a.items()},open('my-answers.json','w'),indent=1)
print(hashlib.sha256(open('my-answers.json','rb').read()).hexdigest())
