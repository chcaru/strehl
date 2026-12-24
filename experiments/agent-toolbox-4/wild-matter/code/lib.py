"""Camera colour of the dragonfly master, quarter size. sRGB(linear) -> the camera's own three numbers, white-balanced."""
import numpy as np, cv2
D='G:/strehl-work/tb4-trial-dragonfly/'; O='G:/strehl-work/tb4-wild-matter/'
cv2.setNumThreads(4); DN=14848.
X2C=np.array([[.8200,-.2976,-.0719],[-.4296,1.2053,.2532],[-.0429,.1282,.5774]])
S2X=np.array([[.4124564,.3575761,.1804375],[.2126729,.7151522,.0721750],[.0193339,.1191920,.9503041]])
A=X2C@S2X; AN=A/A.sum(1,keepdims=True)          # sRGB -> balanced camera
def cam(v): return v@AN.T.astype(np.float32)
def uncam(c): return c@np.linalg.inv(AN).T.astype(np.float32)
def enc(x): x=np.clip(x,0,1); return np.where(x<=.0031308,x*12.92,1.055*np.maximum(x,1e-9)**(1/2.4)-.055)
