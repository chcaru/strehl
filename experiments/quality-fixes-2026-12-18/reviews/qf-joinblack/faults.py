"""What light the faults of today lie at, and which of the two exposures reads what (question 1), and the ten tabled pixels by hand (question 1)."""
from mine import *
guard()
for f,k,_ in PLACES:
    P=Place(f,k); a,b=P.lineA(P.today())
    for word,m in (('under',a),('over',b)):
        if not m.any(): continue
        q=lambda v:np.round(np.percentile(v[m],(10,50,90))).astype(int).tolist()
        print(f,word,m.sum(),'| 10, 50, 90 %: least of the 16',q(P.low16),'long pull',q(P.long),'written',q(P.today()),'| one of the four at the pin at',(P.four>=PIN)[m].sum(),', own colour\'s four at the pin',(P.four_own>=PIN)[m].sum(),'| light by colour',[int((m[[i for i,s in enumerate(P.sites) if s[2]==c]]).sum()) for c in range(3)])
# by hand: three of the ten, colour, x, y of the cut
for f,k,want in (('s126',126,((2,17,121),(2,61,61))),('s95',95,((1,66,81),(2,53,39)))):
    P=Place(f,k)
    for c,x,y in want:
        p=P.sites.index([x%2,y%2,c]); i=(p,y//2,x//2)
        for e,name in ((0,'long '),(1,'short')):
            X,Y=P.at[e][0][i],P.at[e][1][i]; fx,fy=int(np.floor(X)),int(np.floor(Y)); S=P.exp[e]
            wx,wy=[np.round(np.array(weights(v)),3) for v in (X-fx,Y-fy)]
            print(f,'xyc'[2],c,(x,y),name,'at %.3f %.3f'%(X-fx,Y-fy),'16 samples (shifts put right)',np.round(S.put[c][fy-1:fy+3,fx-1:fx+3],1).tolist(),'weights',wx.tolist(),wy.tolist(),'= %.2f'%pull(S.put[c],np.array([X]),np.array([Y]))[0])
        print('      window',P.window[i],'four',P.four[i],'weight',ramp(P.window[i]),'ratio %.2f'%P.ratio,'written',P.engine[i])
