import numpy as np,cv2
a=np.load('cy.npy',mmap_mode='r')
C=[(3930,560,580),(2430,420,600),(5060,770,720),(2100,1420,580),(2470,1480,760),(1200,1560,560),(3700,2580,640),(2900,2560,520),(1840,3160,640),(2260,3780,800),(2380,5080,720),(2780,7180,740),(520,4020,680),(3980,4880,520),(3420,480,560),(760,6450,660)]
cs=[]
for i,(x,y,s) in enumerate(C):
    c=(a[y:y+s,x:x+s]>>8).astype('uint8'); c=cv2.resize(c,(470,470),interpolation=cv2.INTER_AREA); cv2.putText(c,str(i+1),(6,24),0,.8,(255,255,255),2); cs.append(cv2.copyMakeBorder(c,3,3,3,3,cv2.BORDER_CONSTANT,value=(60,60,60)))
cv2.imwrite('rooms/cand.jpg',np.vstack([np.hstack(cs[i:i+4]) for i in range(0,16,4)])[...,::-1],[1,92])
