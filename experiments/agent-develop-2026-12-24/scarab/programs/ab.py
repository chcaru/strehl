import cv2,numpy as np,sys
a=np.rot90(cv2.imread('out/bar-careful3-small.png'),1); r=[cv2.resize(a,(1000,1500),interpolation=cv2.INTER_AREA)[60:1440]]
for n in sys.argv[1:]: r.append(cv2.resize(cv2.imread('look/%s.jpg'%n),(1000,1500),interpolation=cv2.INTER_AREA)[60:1440])
cv2.imwrite('look/ab.jpg',np.hstack(r),[1,93])
