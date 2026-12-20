$ErrorActionPreference = 'Continue'
Set-Location C:\strehl-scratch\impl\qf-veilseam\scripts
$t = 'C:\strehl-scratch\impl\qf-veilseam\tables'
$jobs = @(
    @('rim', 'today', 'window', 'win+side1', 'win+side2', 'win+side3', 'side2/f', 'win+side2/f',
      'win+side2@-8', 'win+side2@-4', 'win+side2@-2', 'win+side2@2', 'win+side2@4', 'win+side2@8',
      'win+side2@j4', 'winbad', 'winbad+side2'),
    @('nostep', 'today', 'window', 'side2', 'win+side2'),
    @('ground', 'today', 'window', 'side2', 'win+side2'),
    @('slope', 'today', 'forced'),
    @('hair', 'today', 'window', 'side2', 'win+side2')
)
$procs = @()
foreach ($j in $jobs) {
    $name = $j[0]
    $arms = $j[1..($j.Count - 1)]
    $procs += Start-Process python -ArgumentList (@('-I', 'plant.py', $name, "$t\plant-$name-2.txt") + $arms) `
        -PassThru -NoNewWindow -RedirectStandardOutput "$t\plant-$name-2.log" -RedirectStandardError "$t\plant-$name-2.err"
}
foreach ($p in $procs) { $p.WaitForExit(); "pid $($p.Id) exit $($p.ExitCode)" }
