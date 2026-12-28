import json, sys
o='G:/strehl-work/tb-review-near/out/'
R={'scarab-3':([2,4,6,7,10,12,13,14,16,17,18,19,21,22,25,28,29,36,38,39],[31]),'beetle':([0,4,5,9,10,11,13,14,15,24,25,28,29,32,33,35,37],[12,18,39])}
for n,(real,doubt) in R.items():
    k=json.load(open(o+f'worst-{n}-key.json'))
    for w in k: print(n,w,len(k[w]),'real',sum(q in real for q in k[w]),'doubt',[q for q in k[w] if q in doubt],'not',[q for q in k[w] if q not in real+doubt], 'ranks of doubt', [k[w].index(q) for q in doubt if q in k[w]])
