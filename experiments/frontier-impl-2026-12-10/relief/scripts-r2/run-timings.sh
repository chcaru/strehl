#!/bin/bash
# Lane relief, round 2: every rule 51 cell, in order; each script takes the root's idle line before each cell
# and stops cleanly if the machine is not idle. Run only in a quiet window.
S=/c/strehl-scratch/impl/wt/relief/experiments/frontier-impl-2026-12-10/relief/scripts-r2
D=/c/strehl-scratch/impl/wt/relief/experiments/frontier-impl-2026-12-10/relief/results/timing
T=/c/strehl-scratch/impl/relief/r2/timing
mkdir -p $T
cd $S
log=$T/runs.log
echo "start $(date)" >> $log
powershell -NoProfile -ExecutionPolicy Bypass -File 'C:\strehl-scratch\impl\root\idle.ps1' >> $log; powershell -NoProfile -ExecutionPolicy Bypass -File 'C:\strehl-scratch\impl\relief\r2\load.ps1' >> $log
python -I smooth2.py $T/default B N0 N1 N1 N0 B B N0 N1 >> $log 2>&1
powershell -NoProfile -ExecutionPolicy Bypass -File 'C:\strehl-scratch\impl\relief\r2\load.ps1' >> $log
python -I smooth2.py $T/drag --script $D/drag-script.json B N0 N1 N1 N0 B >> $log 2>&1
powershell -NoProfile -ExecutionPolicy Bypass -File 'C:\strehl-scratch\impl\relief\r2\load.ps1' >> $log
python -I smooth2.py $T/cause --script $D/drag-script.json R1 R1t28 R1t28 R1 R1 R1t28 >> $log 2>&1
powershell -NoProfile -ExecutionPolicy Bypass -File 'C:\strehl-scratch\impl\relief\r2\load.ps1' >> $log
python -I smooth2.py $T/dragfinal --script $D/drag-final-script.json N0 N1 N1 N0 N0 N1 >> $log 2>&1
powershell -NoProfile -ExecutionPolicy Bypass -File 'C:\strehl-scratch\impl\root\idle.ps1' >> $log; powershell -NoProfile -ExecutionPolicy Bypass -File 'C:\strehl-scratch\impl\relief\r2\load.ps1' >> $log
python -I final2.py /c/strehl-scratch/impl/relief/r2/bin/Strehl-relief-round2.exe /c/strehl-scratch/impl/relief/r2/smooth/run-plain $T/final-N0 4 >> $log 2>&1
python -I final2.py /c/strehl-scratch/impl/relief/r2/bin/Strehl-relief-round2.exe /c/strehl-scratch/impl/relief/r2/smooth/run-relief $T/final-N1 4 >> $log 2>&1
powershell -NoProfile -ExecutionPolicy Bypass -File 'C:\strehl-scratch\impl\relief\r2\load.ps1' >> $log
python -I timing3.py $T/exports >> $log 2>&1
powershell -NoProfile -ExecutionPolicy Bypass -File 'C:\strehl-scratch\impl\root\idle.ps1' >> $log; powershell -NoProfile -ExecutionPolicy Bypass -File 'C:\strehl-scratch\impl\relief\r2\load.ps1' >> $log
echo "end $(date)" >> $log
