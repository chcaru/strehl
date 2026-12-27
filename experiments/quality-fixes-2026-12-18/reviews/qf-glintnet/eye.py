import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
from PIL import Image, ImageDraw
D='G:/strehl-work/qf-glintnet/deck-b/card-%02d.png'
# my order for the eye: A, shot, B, the brighter row, 5x nearest
for a in range(1,49,2):
    out=Image.new('RGB',(1370,940),(60,60,60)); d=ImageDraw.Draw(out)
    for r,n in enumerate((a,a+1)):
        c=Image.open(D%n).convert('RGB')
        for k,x in enumerate((280,0,560)):
            p=c.crop((x,306,x+270,576)).resize((90,90),Image.NEAREST).resize((450,450),Image.NEAREST)
            out.paste(p,(k*460,r*470+18)); d.text((k*460+4,r*470+3),'%d %s'%(n,('A','shot','B')[k]),fill=(255,230,100))
    out.save('eye/e%02d.png'%a)
