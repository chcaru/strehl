$ErrorActionPreference = 'Continue'
Set-Location C:\strehl-scratch\impl\qf-veilseam\scripts
$t = 'C:\strehl-scratch\impl\qf-veilseam\tables'
$jobs = @(
    @('rim', 'today', 'post2', 'post3', 'post2@-4', 'post2@-8', 'post2@4', 'post2@8', 'post2/bad'),
    @('step', 'today', 'post2', 'post2@-4', 'post2@4'),
    @('ground', 'today', 'post2', 'post2@-4', 'post2@4'),
    @('nostep', 'today', 'post2'),
    @('hair', 'today', 'post2')
)
$procs = @()
foreach ($j in $jobs) {
    $name = $j[0]
    $arms = $j[1..($j.Count - 1)]
    $procs += Start-Process python -ArgumentList (@('-I', 'plant.py', $name, "$t\plant-$name-4.txt") + $arms) `
        -PassThru -NoNewWindow -RedirectStandardOutput "$t\plant-$name-4.log" -RedirectStandardError "$t\plant-$name-4.err"
}
foreach ($p in $procs) { $p.WaitForExit(); "pid $($p.Id) exit $($p.ExitCode)" }
