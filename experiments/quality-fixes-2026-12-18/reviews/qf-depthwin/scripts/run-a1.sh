#!/usr/bin/env bash
# Re-measure the author's whole-frame audit and the fusion review's colour audit on the kept masters.
set -u
S=/c/strehl-scratch/impl/qf-review-depthwin
A=/c/strehl-scratch/impl/qf-depthwin/work
T=$S/tables
cd $S/scripts
py() { python -I "$@"; }
py audit.py $A/Doff/master.tiff $A/Dwin3/master.tiff $T/audit-Dwin3 > $T/audit-Dwin3.out 2>&1; echo "audit Dwin3 exit $?"
py audit.py $A/Loff/master.tiff $A/Lwin2/master.tiff $T/audit-Lwin2 > $T/audit-Lwin2.out 2>&1; echo "audit Lwin2 exit $?"
py fusion/audit.py $A/Loff/master.tiff $A/Lwin2/master.tiff $T/faudit-Lwin2 > $T/faudit-Lwin2.txt 2>&1; echo "faudit Lwin2 exit $?"
py fusion/audit.py $A/Doff/master.tiff $A/Dwin3/master.tiff $T/faudit-Dwin3 > $T/faudit-Dwin3.txt 2>&1; echo "faudit Dwin3 exit $?"
py fusion/audit.py $A/Woff/master.tiff $A/Wwin3/master.tiff $T/faudit-Wwin3 > $T/faudit-Wwin3.txt 2>&1; echo "faudit Wwin3 exit $?"
py lines.py $A/Loff/master.tiff $A/Lwin2/master.tiff $A/Lwinu/master.tiff $A/Loffu/master.tiff $A/Lpo/master.tiff > $T/lines-ladder.txt 2>&1; echo "lines exit $?"
py scatter.py box 5776 2752 16 16 $A/Doff/master.tiff $A/Dwin3/master.tiff $A/Dwin3u/master.tiff $A/Dglob3/master.tiff > $T/scatter-box.txt 2>&1
py scatter.py box 5712 2688 128 128 $A/Doff/master.tiff $A/Dwin3/master.tiff >> $T/scatter-box.txt 2>&1; echo "scatter exit $?"
py scatter.py scan $A/Doff/master.tiff 30 > $T/scatter-scan-Doff.txt 2>&1
py scatter.py scan $A/Dwin3/master.tiff 30 > $T/scatter-scan-Dwin3.txt 2>&1; echo "scan exit $?"
