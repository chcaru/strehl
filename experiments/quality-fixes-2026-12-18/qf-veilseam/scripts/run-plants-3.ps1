$ErrorActionPreference = 'Continue'
Set-Location C:\strehl-scratch\impl\qf-veilseam\scripts
$t = 'C:\strehl-scratch\impl\qf-veilseam\tables'
$jobs = @(
    @('rim', 'today', 'wn', 'near2', 'wn+near2', 'wn+near3', 'wn+near2@-4', 'wn+near2@-8', 'wn+near2@4',
      'wn+near2@j4'),
    @('step', 'today', 'wn', 'near2', 'wn+near2', 'wn+near2@-4', 'wn+near2@4'),
    @('ground', 'today', 'wn', 'near2', 'wn+near2', 'wn+near2@-4', 'wn+near2@4'),
    @('nostep', 'today', 'wn+near2'),
    @('hair', 'today', 'near2', 'wn+near2')
)
$procs = @()
foreach ($j in $jobs) {
    $name = $j[0]
    $arms = $j[1..($j.Count - 1)]
    $procs += Start-Process python -ArgumentList (@('-I', 'plant.py', $name, "$t\plant-$name-3.txt") + $arms) `
        -PassThru -NoNewWindow -RedirectStandardOutput "$t\plant-$name-3.log" -RedirectStandardError "$t\plant-$name-3.err"
}
foreach ($p in $procs) { $p.WaitForExit(); "pid $($p.Id) exit $($p.ExitCode)" }
