$ErrorActionPreference = 'Continue'
$w = 'C:/strehl-scratch/impl/qf-review-depthwin/work'
$s = 'C:/strehl-scratch/impl/qf-veilseam/scripts'
$t = 'C:/strehl-scratch/impl/qf-veilseam/tables'
foreach ($n in 3, 5, 7) {
    python -I "$s/veilblend.py" "$w/P41to52/master.tiff@10,-4" "$w/P10to20/master.tiff@54,-13" 751 $n *> "$t/repro-veilblend-n$n.txt"
    "veilblend n$n exit $LASTEXITCODE"
}
python -I "$s/veilabs.py" "$w/Coff/master.tiff@751,0" "$w/Cwin/master.tiff@751,0" "$w/P41to52/master.tiff@761,-4" "$w/P47/master.tiff@776,-6" *> "$t/repro-veilabs.txt"
"veilabs exit $LASTEXITCODE"
python -I "$s/regveil.py" "$w/Coff/master.tiff" "$w/P10to20/master.tiff" *> "$t/repro-regveil-P10to20.txt"
"regveil P10to20 exit $LASTEXITCODE"
python -I "$s/regveil.py" "$w/Coff/master.tiff" "$w/P41to52/master.tiff" *> "$t/repro-regveil-P41to52.txt"
"regveil P41to52 exit $LASTEXITCODE"
