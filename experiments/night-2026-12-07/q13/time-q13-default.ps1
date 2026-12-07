# Q13 after the default flip (one window under the lock, from 04:35): the build it replaces on the scarab
# (GPU fold, journal-less; the earlier sweep was cut before it), the new build with no switch set (default
# auto) on both captures, cold, journal-less and warm, and the step-1 butterfly CPU-fold cold run of the
# build it replaces again (step 1's was taken at 28 % host load). Every master's pixels hashed.
param([string]$Scratch = 'C:\strehl-scratch\night\q13')
$script = Join-Path $PSScriptRoot 'time-first-render.py'
$new = Join-Path $Scratch 'strehl-q13d.exe'
$base = Join-Path $Scratch 'strehl-base.exe'
$butterfly = 'butterfly=D:\StrehlCaptures\stack-1796590004308-2293'
$scarab = 'scarab=D:\StrehlCaptures\stack-1796268703331-23913'
python $script --not-before=04:35 --cli=$base --tag=base-gpu --folds=gpu --arms=nojournal --keep-cache --hash $scarab
python $script --cli=$new --tag=q13-default --folds=gpu --arms=cold,nojournal,warm --keep-cache --hash $butterfly $scarab
python $script --cli=$base --tag=base-cpu-cold --folds=cpu --arms=cold --hash $butterfly
Remove-Item -Recurse -Force (Join-Path $Scratch 'cache') -ErrorAction SilentlyContinue
'done'
