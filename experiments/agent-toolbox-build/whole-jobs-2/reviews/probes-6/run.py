"""python run.py <script> [words]: a script under the memory guard, and only while no quiet flag stands (code 9 else)."""
import os
import pathlib
import runpy
import sys
if any((pathlib.Path('C:/strehl-scratch/impl/locks') / n).exists() for n in ('quiet.flag',)):
    print('the quiet flag stands: nothing was started')
    sys.exit(9)
sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard                                                                 # noqa: E402
memguard.limit(2.5)
sys.argv = sys.argv[1:]
sys.path[0] = os.path.dirname(os.path.abspath(sys.argv[0]))
runpy.run_path(sys.argv[0], run_name='__main__')
