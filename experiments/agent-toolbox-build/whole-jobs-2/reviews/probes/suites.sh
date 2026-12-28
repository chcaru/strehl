. /g/strehl-work/tb-review-wholejobs2/env.sh
cd $G
sed 's/in M.items():/in list(M.items())[2:]:/' cure-out.py > cure-out2.py
python -u cure-out2.py > cure-out2.txt 2>&1
for k in $(seq 20); do python $W/scripts/test-bench-whole.py Whole.test_one_that_asks_too_much_keeps_none_of_its_kind_back > flake2.log 2>&1 && echo ok || echo bad; done | sort | uniq -c > flake2.txt
for k in 1 2 3 4 5; do BENCH_STORE= python $W/scripts/test-bench-guards.py > guards-$k.txt 2>&1; done
for k in 1 2 3; do python $W/scripts/test-bench-whole.py > whole-$k.txt 2>&1; done
python $W/scripts/test-help.py Pages > pages2.txt 2>&1
echo done > suites.done
