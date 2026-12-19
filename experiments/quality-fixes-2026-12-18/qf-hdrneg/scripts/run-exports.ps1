$py = 'python'
$s = 'C:\strehl-scratch\impl\qf-hdrneg\scripts\exports.py'
$b = 'C:\strehl-scratch\impl\qf-hdrneg\bin'
$all = @('moth:hdr,web,sdr-web,sdr-full', 'green-gold-scarab:hdr,web,sdr-web,sdr-full', 'green-scarab:hdr,web', 'dragonfly:hdr,web', 'glitter-weevil:hdr,web')
& $py -I $s "$b\base-export.exe" base @all
if ($LASTEXITCODE -ne 0) { "base stopped $LASTEXITCODE"; exit $LASTEXITCODE }
& $py -I $s "$b\head-export.exe" odd @all
if ($LASTEXITCODE -ne 0) { "odd stopped $LASTEXITCODE"; exit $LASTEXITCODE }
& $py -I $s "$b\head-export.exe" unset 'moth:hdr,web' 'green-gold-scarab:hdr,web'
if ($LASTEXITCODE -ne 0) { "unset stopped $LASTEXITCODE"; exit $LASTEXITCODE }
& $py -I $s "$b\head-export.exe" pass 'moth:hdr,web' 'green-gold-scarab:hdr,web'
"all done $LASTEXITCODE"
