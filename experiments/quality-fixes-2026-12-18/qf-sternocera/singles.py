import sys,json,importlib.util
sys.path.insert(0,'.')
import jav,paper
s=importlib.util.spec_from_file_location('ff','find-focus.py'); ff=importlib.util.module_from_spec(s); s.loader.exec_module(ff)
name,pos=sys.argv[1],[int(x) for x in sys.argv[2].split(',')]
code=int(sys.argv[3]) if len(sys.argv)>3 else 1048586
s=jav.still()
if s.get('shots_per_plane')!=1: jav.cmd('pixel_shift',shots=1); jav.still()
try: print('FOLDER',ff.run_at(name,pos,[code]*len(pos)))
finally:
    jav.cmd('pixel_shift',shots=4); jav.say('shots back',jav.brief(jav.still())['shots'])
