#!/usr/bin/env bash
# False-colour classes at fused highlights, with the failing inputs.
set -u
S=/c/strehl-scratch/impl/qf-review-depthwin
A=/c/strehl-scratch/impl/qf-depthwin/work
T=$S/tables
cd $S/scripts
{
echo "== identity (Doff vs Doff3)"; python -I pl.py classes $A/Doff/master.tiff $A/Doff3/master.tiff; echo "exit $?"
echo "== planted rims (Doff)"; python -I pl.py classes $A/Doff/master.tiff plant; echo "exit $?"
echo "== dragonfly window (Dwin3)"; python -I pl.py classes $A/Doff/master.tiff $A/Dwin3/master.tiff; echo "exit $?"
echo "== ladder window (Lwin2)"; python -I pl.py classes $A/Loff/master.tiff $A/Lwin2/master.tiff; echo "exit $?"
echo "== ladder patch opened (Lpo)"; python -I pl.py classes $A/Loff/master.tiff $A/Lpo/master.tiff; echo "exit $?"
echo "== weevil window (Wwin3)"; python -I pl.py classes $A/Woff/master.tiff $A/Wwin3/master.tiff; echo "exit $?"
} > $T/pl-classes.txt 2>&1
echo done
