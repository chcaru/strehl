#!/usr/bin/env bash
# Strict magenta class, and today's clamp-held share (Loff against the fusion review's Lunc, same framing).
set -u
S=/c/strehl-scratch/impl/qf-review-depthwin
A=/c/strehl-scratch/impl/qf-depthwin/work
F=/c/strehl-scratch/impl/qf-review-fusion/work
T=$S/tables
cd $S/scripts
{
echo "== identity (Doff vs Doff3)"; python -I pl.py classes-strict $A/Doff/master.tiff $A/Doff3/master.tiff; echo "exit $?"
echo "== dragonfly window (Dwin3)"; python -I pl.py classes-strict $A/Doff/master.tiff $A/Dwin3/master.tiff; echo "exit $?"
echo "== ladder window (Lwin2)"; python -I pl.py classes-strict $A/Loff/master.tiff $A/Lwin2/master.tiff; echo "exit $?"
echo "== ladder patch opened (Lpo)"; python -I pl.py classes-strict $A/Loff/master.tiff $A/Lpo/master.tiff; echo "exit $?"
echo "== ladder global +-5 (review Lw5, own solve: registration not applied, read as a whole-frame count only)"; python -I pl.py classes-strict $A/Loff/master.tiff $F/Lw5/master.tiff; echo "exit $?"
} > $T/pl-classes-strict.txt 2>&1
{
python -I pl.py clamp $A/Loff/master.tiff $F/Lunc/master.tiff today; echo "exit $?"
} > $T/pl-clamp-today.txt 2>&1
echo done
