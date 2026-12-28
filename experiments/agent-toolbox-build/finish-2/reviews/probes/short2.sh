B=G:/strehl-work/tb-review-finish2; P=$B/probes; . $P/env.sh; cd $B; N=G:/strehl-work/tb-finish2; W=C:/strehl-scratch/impl/wt/tb-review-finish2
until grep -q DONE $P/short.log; do sleep 4; done
room; python -B $P/two.py; room; python -B $P/jpg.py $N/final/sternocera-b-deep-newer-merge.tif $N/final/sternocera-b-deep-newer-merge.jpg
mkdir -p mut; git -C $W archive 127dc849c scripts finishes shelf studies crates/strehl-cli/src/switches.toml AGENTS.md | tar -x -C mut
python -B - <<'PY'
import subprocess, sys, pathlib
T = pathlib.Path('G:/strehl-work/tb-review-finish2/mut'); f = T/'scripts/bench/remake.py'; src = f.read_text('utf-8')
for what, a, b, t in (('later rows not run again', "again = bool(fresh & {_file(q) for q in r['reads']})", 'again = False', 'test_the_rows_after_a_changed_fill_run_again'),
                      ('the row runs on the own merge too', "return r.get('only') == OTHER and not self.another", 'return False', 'test_a_row_for_another_merge_alone'),
                      ('nothing', 'NEAR = 12', 'NEAR = 12', 'test_the_rows_after_a_changed_fill_run_again')):
    assert src.count(a) == 1; f.write_text(src.replace(a, b), 'utf-8')
    p = subprocess.run([sys.executable, '-B', str(T/'scripts/test-bench-remake.py'), '-k', t], capture_output=True, text=True, encoding='utf-8', errors='replace'); f.write_text(src, 'utf-8')
    print(what, '|', t, '|', p.returncode, [l[:150] for l in p.stderr.splitlines() if l.startswith(('Ran', 'AssertionError'))], flush=True)
PY
cd $W; python -B scripts/test-bench-remake.py 2>&1 | tail -4; python -B scripts/test-help.py 2>&1 | tail -4; for t in finishes shelf studies; do python -B scripts/$t.py --check; done; python -B scripts/bench | wc -l; echo DONE2
