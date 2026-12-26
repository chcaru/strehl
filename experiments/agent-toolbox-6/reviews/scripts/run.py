import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import os, runpy, time
os.environ['NO_CARD'] = '1'; os.environ['CUDA_VISIBLE_DEVICES'] = ''
sys.dont_write_bytecode = True
p = sys.argv[1]; sys.argv = sys.argv[1:]; sys.path[0] = os.path.dirname(os.path.abspath(p))
t = time.time()
try:
    runpy.run_path(p, run_name='__main__')
finally:
    import psutil; print('TOOK %.0f s, peak %.2f GB' % (time.time() - t, psutil.Process().memory_info().peak_wset / 1e9), flush=True)
