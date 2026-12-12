cd /c/strehl-scratch/impl/review-gate6
S=C:/strehl-scratch/impl/review-gate6/strehl-review.exe; V=C:/strehl-scratch/impl/review-gate6/strehl-var.exe
python runq.py p4a.txt $S runs4.log && python runq.py p4b.txt $V runs4.log && python runq.py p4c.txt $V runs4.log && python runq.py p4d.txt $S runs4.log && python runq.py p4e.txt $V runs4.log
python runq.py p4f.txt $S runs4.log
