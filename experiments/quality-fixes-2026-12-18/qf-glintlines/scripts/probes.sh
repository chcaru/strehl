#!/bin/bash
S=G:/strehl-work/qf-glintlines; export LOCALAPPDATA=$S/local TEMP=$S/tmp TMP=$S/tmp STREHL_CAPTURES=$S/none STREHL_FOURSHOT_CAPTURES=$S/none
cd /c/strehl-scratch/impl/wt/qf-glintlines/crates/strehl-cli; $1 glint_spare --nocapture --test-threads 1 > $S/log/$2.txt 2>&1; echo "probes $2: exit $?"; grep -h "LowPass: \|Layer: \|^test .*\(ok\|FAILED\)$\|^test result" $S/log/$2.txt | sort -u | cut -c1-230
