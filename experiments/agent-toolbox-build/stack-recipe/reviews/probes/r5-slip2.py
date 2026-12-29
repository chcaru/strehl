import os, subprocess, sys
from pathlib import Path
f = Path('lane5/scripts/bench/render.py'); whole = f.read_text('utf-8'); line = "    cost, light = reads.foretell("
assert whole.count(line) == 1
f.write_text(whole.replace(line, "    getattr(os, 'unlink')(at) if (at := pathlib.Path(stack) / 'mine.txt').exists() else None\n" + line), 'utf-8', newline='')
try:
    env = os.environ | {'TREE_OF': str(Path('lane5/scripts').resolve())}
    print(subprocess.run([sys.executable, '-B', 'lane5/scripts/test-bench-withstack.py', '-k', 'test_v_one_class', '-k', 'test_v_the_head'], env=env, capture_output=True, text=True).stderr[-60:])
    print([l for l in subprocess.run([sys.executable, '-B', 'r5-heard.py'], env=env, capture_output=True, text=True, encoding='utf-8', errors='replace').stdout.splitlines() if 'heard' in l])
finally: f.write_text(whole, 'utf-8', newline='')
