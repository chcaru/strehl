"""python heldagain.py : W1's held.py, text unchanged, on its kept window, writing nothing"""
import sys, numpy as np, cv2, os
D='G:/strehl-work/tb4-wild-stars/'; RD=np.load; np.load=lambda f,**k:RD(str(f).replace('../',D),**k); np.savez=lambda *a,**k:None; cv2.imwrite=lambda *a:True; sys.argv=['held.py','scarab']
exec(compile(open(os.path.dirname(os.path.abspath(__file__))+'/../wild-stars/code/held.py').read(),'held','exec'))
