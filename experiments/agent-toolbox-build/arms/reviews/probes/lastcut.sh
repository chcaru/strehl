# The last look: the naming rule and the list of the 24 taken out in a COPY, one at a time.
cd /g/strehl-work/tb-review-arms; W=/c/strehl-scratch/impl/wt/tb-review-arms
rm -rf tree; mkdir -p tree/crates tree/experiments; cp -r $W/{scripts,shelf,finishes,studies,docs,AGENTS.md,README.md} tree/; cp -r $W/experiments/agent-toolbox-4 tree/experiments/; cp -r $W/crates/strehl-cli $W/crates/strehl-core tree/crates/
unset BENCH_PROGRAM BENCH_STORE BENCH_LOCKS BENCH_HOME BENCH_HISTORY; export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4
cd tree
t() { git diff --no-index --quiet $W/scripts/bench/$2 scripts/bench/$2 && [ "$1" != "as it is" ] && echo "NOT CHANGED"; echo "$1: $(python -B scripts/test-bench-arms.py 2>&1 | grep -E '^FAIL|^ERROR|^Ran|^OK' | sed 's/(__main__[^)]*)//' | tr '\n' ' ' | cut -c1-420)"; cp $W/scripts/bench/$2 scripts/bench/$2; }
t "as it is" price.py
sed -i 's/held\.meshed(v, net)/(net > nets.OVER)/' scripts/bench/price.py; t "every counted square names" price.py
sed -i 's/held\.meshed(v, net)/np.zeros_like(net, bool)/' scripts/bench/price.py; t "nothing is ever named" price.py
sed -i 's/(net > nets.OVER, held\.meshed(v, net))/(held.meshed(v, net), held.meshed(v, net))/' scripts/bench/price.py; t "the rule cuts the count too" price.py
sed -i 's/^PAIRS, PART, REACH = 4,/PAIRS, PART, REACH = 1,/' scripts/bench/nets.py; t "one pair is enough" nets.py
sed -i 's/ - np.maximum(self.high\[own\], -self.low\[own\])//' scripts/bench/nets.py; t "the planes' own mesh is not taken off" nets.py
sed -i "s/^    'STREHL_FUSION': (/    'STREHL_FUSIONX': (/" scripts/bench/arms.py; t "one of the 24 gone" arms.py
sed -i "s/if name in ELSEWHERE else/if False else/" scripts/bench/help.py; t "the page forgets the 24" help.py
