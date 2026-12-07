# Q13 before/after timings (rule 51) and pixel identity (rule 50), one capture after another:
# the new build with the device group check off, on, on, off (cold then journal-less render each),
# GPU fold; then the CPU fold (journal-less) for the build it replaces and the new build; then the
# build it replaces on the GPU fold, journal-less. Every master's pixels hashed.
param([string]$Scratch = 'C:\strehl-scratch\night\q13')
$script = Join-Path $PSScriptRoot 'time-first-render.py'
$new = Join-Path $Scratch 'strehl-q13.exe'
$base = Join-Path $Scratch 'strehl-base.exe'
$caps = @('butterfly=D:\StrehlCaptures\stack-1796590004308-2293', 'scarab=D:\StrehlCaptures\stack-1796268703331-23913')
foreach ($cap in $caps) {
    $i = 0
    foreach ($sw in 'off', 'auto', 'auto', 'off') {
        python $script --cli=$new --tag="q13-$sw$i" --folds=gpu --arms=cold,nojournal --keep-cache --hash "STREHL_GROUP_CHECK_DEVICE=$sw" $cap
        $i++
    }
    python $script --cli=$base --tag=base-cpu --folds=cpu --arms=nojournal --keep-cache --hash $cap
    python $script --cli=$new --tag=q13-cpu --folds=cpu --arms=nojournal --keep-cache --hash STREHL_GROUP_CHECK_DEVICE=auto $cap
    python $script --cli=$base --tag=base-gpu --folds=gpu --arms=nojournal --hash $cap
}
'done'
