import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5); sys.path.pop(0)
import os, runpy
sys.argv = [os.path.abspath(sys.argv[1]), *sys.argv[2:]]; sys.path[0] = os.path.dirname(sys.argv[0])
runpy.run_path(sys.argv[0], run_name='__main__')
