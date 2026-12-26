#!/bin/bash
# the built tests, under the card lock (called by job.py)
cd /c/strehl-scratch/impl/wt/qf-glintlines/crates/strehl-cli; S=G:/strehl-work/qf-glintlines; export LOCALAPPDATA=$S/local TEMP=$S/tmp TMP=$S/tmp STREHL_CAPTURES=$S/none STREHL_FOURSHOT_CAPTURES=$S/none
LIB=$(grep -o 'release[\\/]deps[\\/]strehl[a-z_]*-[0-9a-f]*\.exe' $S/log/t2.txt | sed -n 1p | tr '\\' /); PIT=$(cat $S/log/t2.txt $S/log/t3.txt | grep -o "release[\\/]deps[\\/]pits_whole-[0-9a-f]*\.exe" | tail -1 | tr "\\\\" /); T=/g/strehl-work/qf-glintring/target; echo "$LIB $PIT"
case $1 in
 glint) $T/$LIB glint --nocapture > $S/log/glint.txt 2>&1; echo "glint $?"; $T/$LIB the_measured_rim_is_the_same_on_either_fold --ignored --nocapture > $S/log/glint-card.txt 2>&1; echo "either fold $?"
   PITS_WHOLE_PROGRAM=$S/bin/strehl.exe PITS_WHOLE_KEEP=1 $T/$PIT spared --include-ignored --nocapture --test-threads 1 > $S/log/spared.txt 2>&1; echo "spared $?";;
 spared) PITS_WHOLE_PROGRAM=$S/bin/strehl.exe PITS_WHOLE_KEEP=1 $T/$PIT spared --include-ignored --nocapture --test-threads 1 > $S/log/spared.txt 2>&1; echo "spared $?";;
 lib) $T/$LIB > $S/log/lib.txt 2>&1; echo "lib $?";;
 pits) PITS_WHOLE_PROGRAM=$S/bin/strehl.exe $T/$PIT --include-ignored --test-threads 1 > $S/log/pits.txt 2>&1; echo "pits $?";;
esac
grep -h "^test result\|FAILED$" $S/log/{glint,glint-card,spared,lib,pits}.txt 2>/dev/null; true
