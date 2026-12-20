#!/usr/bin/env bash
# Pass-line measures of my own on the kept masters, with their failing inputs.
set -u
S=/c/strehl-scratch/impl/qf-review-depthwin
A=/c/strehl-scratch/impl/qf-depthwin/work
T=$S/tables
cd $S/scripts
py() { python -I "$@"; }
{
py pl.py clamp $A/Loff/master.tiff $A/Loffu/master.tiff today; echo "exit $?"
py pl.py clamp $A/Lwin2/master.tiff $A/Lwinu/master.tiff window; echo "exit $?"
} > $T/pl-clamp.txt 2>&1
{
py pl.py bluerim $A/Doff/master.tiff $A/Dwin3/master.tiff; echo "exit $?"
py pl.py bluerim $A/Doff/master.tiff plant; echo "exit $?"
py pl.py bluerim $A/Doff/master.tiff $A/Doff3/master.tiff; echo "exit $?"
py pl.py bluerim $A/Loff/master.tiff $A/Lwin2/master.tiff; echo "exit $?"
py pl.py bluerim $A/Woff/master.tiff $A/Wwin3/master.tiff; echo "exit $?"
} > $T/pl-bluerim.txt 2>&1
{
py pl.py peaks $A/Loff/master.tiff self 0.9; echo "exit $?"
py pl.py peaks $A/Loff/master.tiff $A/Lwin2/master.tiff; echo "exit $?"
py pl.py peaks $A/Doff/master.tiff $A/Dwin3/master.tiff; echo "exit $?"
py pl.py peaks $A/Woff/master.tiff $A/Wwin3/master.tiff; echo "exit $?"
} > $T/pl-peaks.txt 2>&1
echo done
