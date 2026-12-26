import json
K=json.load(open('G:/strehl-work/tb-review-window-finish/cols/blind-key.json'))
O={1:'C > A > B > D',2:'C > B > A = D',3:'A > D > B > C',4:'A > B > D > C',5:'A > D > C > B',6:'A > D > B > C',7:'A > C > D > B',8:'D > B > A > C',9:'C > D > A > B',10:'D > B > C = A',11:'B > A > C',12:'A > C > B'}
for n,o in O.items():
    k=K[f'place-{n:02}']; print(n,k['subject'],k['at'],''.join(k.get(c,c) for c in o))
