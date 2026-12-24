import numpy as np,cv2,sys
def grid(name,out,x,y,w,h,s,step=200,lift=1.6):
    a=np.load(name,mmap_mode='r'); c=(a[y:y+h,x:x+w]>>8).astype(np.float32)/255
    c=cv2.resize(c,None,fx=s,fy=s,interpolation=cv2.INTER_AREA); c=(np.clip(c*lift,0,1)**.75*255).astype('uint8')
    for X in range((x//step+1)*step,x+w,step):
        u=int((X-x)*s); c[:,u]=np.maximum(c[:,u],70); cv2.putText(c,str(X),(u+2,12),0,.4,(255,255,255),1,cv2.LINE_AA)
    for Y in range((y//step+1)*step,y+h,step):
        v=int((Y-y)*s); c[v]=np.maximum(c[v],70); cv2.putText(c,str(Y),(2,v-2),0,.4,(255,255,255),1,cv2.LINE_AA)
    cv2.imwrite(out,c[...,::-1],[1,92])
if __name__=='__main__':
    for n,x,y,w,h,s in [('g1',1500,300,3500,2300,.5),('g2',300,2100,2000,2600,.6),('g3',4500,2100,2000,2700,.6),('g4',1000,3700,1300,3100,.6),('g5',4000,4000,1500,3100,.6),('g6',1100,6000,2100,2800,.6),('g7',3000,6400,2200,2500,.6),('g8',2200,5400,2300,1500,.6)]:
        grid('sc.npy',f'apart/{n}.jpg',x,y,w,h,s)
