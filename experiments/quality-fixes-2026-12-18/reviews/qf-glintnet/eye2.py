import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
from PIL import Image, ImageDraw
D='G:/strehl-work/qf-glintnet/deck-b/card-%02d.png'
L=[3,5,8,9,10,11,14,15,16,18,19,20,21,22,24,25,27,31,32,33,37,38,40,42,44,45,46,47,48,30]
for i in range(0,len(L),2):
    out=Image.new('RGB',(1450,1460),(60,60,60)); d=ImageDraw.Draw(out)
    for r,n in enumerate(L[i:i+2]):
        c=Image.open(D%n).convert('RGB')
        for k,x in enumerate((280,560)):
            p=c.crop((x,306,x+270,576)).resize((90,90),Image.NEAREST).resize((720,720),Image.NEAREST)
            p=p.point(lambda v:int(255*(v/255)**0.8))
            out.paste(p,(k*728,r*732+12)); d.text((k*728+4,r*732),'%d %s'%(n,'AB'[k]),fill=(255,230,100))
    out.save('eye/z%02d.png'%(i//2))
