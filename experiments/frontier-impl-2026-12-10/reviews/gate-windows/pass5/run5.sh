cd /c/strehl-scratch/impl/review-gate7
R=C:/strehl-scratch/impl/review-gate7
python runq.py planP.txt $R/strehl-varP.exe runs.log
cp strehl-varP.exe inplace/strehl.exe && python runq.py planI2.txt $R/inplace/strehl.exe runs.log
python runq.py planW.txt $R/strehl-varW.exe runs.log
python swap.py $R/inplace2 $R/strehl-stock.exe $R/strehl-varP.exe cJ g-swap-stock runs.log
python runq.py planJ.txt $R/strehl-varP.exe runs.log
