# The reviewer's own sets on the freeze and on the newest head: is any printed answer another one?
cd G:/strehl-work/tb-review-find2; export WAIT=9000 BENCH_ASKED_LOG=off
for c in 0078cde12 2e8d773e9; do bash scratch/go.sh scratch/askall.py $PWD/trees/$c scratch/said-$c.json unseen/questions-40.tsv unseen/acts-12-and-harmless-8.tsv scratch/extra.tsv unseen/paths-20.tsv; done
