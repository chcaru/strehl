"""Is the made stack the same bytes? Each write in a process of its own, under other settings of numpy and BLAS."""
import hashlib, os, pathlib, subprocess, sys, time
scripts, work = sys.argv[1], pathlib.Path(sys.argv[2])
code = "import sys; sys.path.insert(0, sys.argv[1]); import bench; m = bench.made_stack(sys.argv[2]); m.crossed; m.single"
sums = {}
for name, more in (('a', {}), ('b', {}), ('one-thread', {'OPENBLAS_NUM_THREADS': '1', 'OMP_NUM_THREADS': '1'}),
                   ('plain-cpu', {'NPY_DISABLE_CPU_FEATURES': 'X86_V3 X86_V4'}), ('hash-seed', {'PYTHONHASHSEED': '7'})):
    t = time.time()
    d = subprocess.run([sys.executable, '-c', code, scripts, str(work / name)], env=os.environ | more, capture_output=True, text=True)
    files = {str(p.relative_to(work / name)): hashlib.sha256(p.read_bytes()).hexdigest()
             for p in sorted((work / name).rglob('*')) if p.is_file()}
    sums[name] = files
    print(name, 'rc', d.returncode, len(files), 'files', 'equal to a:', files == sums['a'], round(time.time() - t, 1), 's', d.stderr[-300:])
