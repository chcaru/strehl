import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import runpy, os
f = sys.argv[1]; sys.argv = sys.argv[1:]; sys.path[0] = os.path.dirname(os.path.abspath(f)); runpy.run_path(f, run_name='__main__')
