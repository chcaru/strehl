"""kill.py's second form for the made engine: it holds its stack (the file `hold`), so one that is left behind lives for ever and is seen. PLANT=1: the control, the
engine is made as Python makes it and put into its job afterwards."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import pathlib
src = (pathlib.Path(__file__).parent / 'kill.py').read_text('utf-8')
def r(a, b):
    global src
    assert src.count(a) == 1, a; src = src.replace(a, b)
r("m = bench.made_stack()\n", "shots, program = pathlib.Path(sys.argv[5]), sys.argv[6]\n")
r("bench.window(m.stack, at=m.places[\"pit\"], size=200, store=store, turn=0)", "bench.window(shots, at=(200, 200), size=16, store=store, program=program)")
r("print(\"begins\", flush=True)", '''if os.environ.get("PLANT"):
    import subprocess, _winapi
    class Late(subprocess.Popen):
        def __init__(self, api, job, command, **named):
            super().__init__(command, **named); time.sleep(.02); api.AssignProcessToJobObject(job, int(self._handle))
    pace._Born = Late
print("begins", flush=True)''')
r("    kind = sys.argv[1]; bad = 0; rows = []\n", '''    kind = sys.argv[1]; bad = 0
    import base
    top = pathlib.Path(tempfile.mkdtemp(prefix='kill-engine-')); shots = top / 'shots'; shots.mkdir()
    for k in range(2): (shots / f'made-{k}.ARW').write_bytes(b'a shot of a stack')
    (top / 'engine.py').write_text(base.T.BESIDE + base.T.ENGINE, 'utf-8'); (top / 'hold').write_text('')
    program = top / 'strehl.cmd'; program.write_text(f'@"{sys.executable}" -B "%~dp0engine.py" %*\\r\\n')
''')
r("how, str(x), str(store)]", "how, str(x), str(store), str(shots), str(program)]")
r("else:\n    sys.path.insert(0, str(W / 'scripts'))", "else:\n    pass\n    sys.path.insert(0, str(W / 'scripts'))")
exec(compile(src, 'kill.py', 'exec'))
