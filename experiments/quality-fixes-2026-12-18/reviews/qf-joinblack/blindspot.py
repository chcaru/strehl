"""What line A cannot see: sites where one of the four photosites is at the pin in another colour, while this colour's own samples hold the light. The long exposure is the measure there.
    python -B blindspot.py"""
from mine import *
guard()
LO=BLACK+.75*FULL
for f,k,_ in PLACES:
    P=Place(f,k); t,m,own,before=P.today(),P.mend(),P.mend(own=True),P.mend(build='before')
    on=ramp(P.window)>0
    held=P.sixteen_own<LO                                       # none of the sixteen of this colour near its clip
    for word,at in (('none of the four at the pin',on&held&(P.four<PIN)),('one of the four at the pin, in another colour',on&held&(P.four>=PIN))):
        n=noise(P.long)
        print('%s: %-46s %5d sites; light 10, 50, 90 %% %s'%(f,word,at.sum(),np.percentile(P.long[at],(10,50,90)).astype(int).tolist()))
        for name,v in (('today',t),('mend',m),('mend, by the own colour',own)):
            d=(v-P.long)[at]; lin=np.abs(d)/n[at]
            print('     %-24s off the long pull: mean %+6.0f rms %6.0f DN; over 4 noises of the long one %5.1f %%; over a quarter of the light %5.1f %%'%(name,d.mean(),np.sqrt((d**2).mean()),100*(lin>4).mean(),100*(abs(d)>.25*P.long[at]).mean()))
