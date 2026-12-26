#!/bin/bash
# suites.sh <log tag> <program in bin> <race|races|window|gpu|off>: the checks of step 0, from the programs named in log/<tag>-t.txt and log/<tag>-g.txt. Called by job.py.
S=G:/strehl-work/qf-glintlines; W=/c/strehl-scratch/impl/wt/qf-glintlines; T=$S/target/release/deps; K=$1; P=$S/bin/$2
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 LOCALAPPDATA=$S/local TEMP=$S/tmp TMP=$S/tmp STREHL_CAPTURES=$S/none STREHL_FOURSHOT_CAPTURES=$S/none
exe() { grep -o "$2-[0-9a-f]*\.exe" $S/log/$K-$1.txt | tail -1; }
case $3 in
 race) python -B $S/race.py $T/$(exe t strehl_cli) 1;;
 races) python -B $S/race.py $T/$(exe t strehl_cli) 5;;
 window) cd $W/crates/strehl-cli
   PITS_WHOLE_PROGRAM=$P PITS_WHOLE_KEEP=1 $T/$(exe t pits_whole) --include-ignored --test-threads 1 > $S/log/$K-pits.txt 2>&1; echo "pits-whole $?"; $T/$(exe t keep_window) --include-ignored --test-threads 1 > $S/log/$K-keep.txt 2>&1; echo "keep-window $?"
   $T/$(exe t strehl_cli) either_fold --include-ignored > $S/log/$K-either.txt 2>&1; echo "either fold $?"; grep -h "^test result\|FAILED$\|panicked" $S/log/$K-{pits,keep,either}.txt;;
 gpu) cd $W/crates/strehl-gpu; for e in $(grep -o '[a-z_]*-[0-9a-f]*\.exe' $S/log/$K-g.txt | sort -u); do $T/$e --include-ignored --test-threads 1 > $S/log/$K-gpu-$e.txt 2>&1; echo "$e $? $(grep '^test result' $S/log/$K-gpu-$e.txt | cut -c1-70)"; grep "FAILED$\|panicked" $S/log/$K-gpu-$e.txt; done;;
 off) rm -rf $S/off; python -B $S/off.py $4 $2; r=$?; echo "off.py $r"; python -B $S/offpix.py || exit 7;;
esac
true
