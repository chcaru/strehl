cd /c/strehl-scratch/impl/qf-review-glintsquares; L=../qf-glintsquares; 
for p in n11 gs; do python proto2.py $p mid; python detect.py count counts/$p-mid.json runs/$p-mid/master.tiff | head -1; done
python fringe.py $L/runs/n11-base/master.tiff $L/runs/n11-new-rim/master.tiff runs/n11-{mid,narrow}/master.tiff; python light.py $L/counts/n11-c22.json $L/runs/n11-base/master.tiff $L/runs/n11-new-rim/master.tiff runs/n11-{mid,narrow}/master.tiff
B=../restack/green-scarab/master.tiff
python fringe.py $B $L/runs/gs-new-rim/master.tiff runs/gs-{mid,narrow}/master.tiff; python light.py $L/counts/gs.json $B $L/runs/gs-new-rim/master.tiff runs/gs-{mid,narrow}/master.tiff
