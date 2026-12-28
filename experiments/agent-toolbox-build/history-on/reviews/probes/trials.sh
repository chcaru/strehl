source /g/strehl-work/tb-review-history-on/env.sh; T=G:/strehl-work/tb-review-history-on; cd /g/strehl-work/tb-review-history-on
A="--exe $T/bin/head/strehl-ui.exe --history $T/bin/head/strehl-history.exe --made"
rm -rf tmp/trial tmp/trial-*
bash card.sh python -B mut-src/experiments/agent-toolbox-build/history-on/trial.py $A --out $T/tmp/trial-rest > logs/trial-rest.txt 2>&1; echo "exit $?" >> logs/trial-rest.txt
bash card.sh python -B C:/strehl-scratch/impl/wt/tb-review-history-on/experiments/agent-toolbox-build/history-on/trial.py $A --out $T/tmp/trial-2 > logs/trial-2.txt 2>&1; echo "exit $?" >> logs/trial-2.txt
