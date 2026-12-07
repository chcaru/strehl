# Q13: the runs of time-q13-default.ps1 that overlapped another lane's heavy python run (04:40-04:46:30,
# RAW decodes and CPU), again, with working python processes now counted as intruders.
param([string]$Scratch = 'C:\strehl-scratch\night\q13')
$script = Join-Path $PSScriptRoot 'time-first-render.py'
$new = Join-Path $Scratch 'strehl-q13d.exe'
$base = Join-Path $Scratch 'strehl-base.exe'
$butterfly = 'butterfly=D:\StrehlCaptures\stack-1796590004308-2293'
$scarab = 'scarab=D:\StrehlCaptures\stack-1796268703331-23913'
python $script --cli=$new --tag=q13-default-rerun --folds=gpu --arms=cold,nojournal,warm --keep-cache --hash $butterfly $scarab
python $script --cli=$base --tag=base-gpu-rerun --folds=gpu --arms=nojournal --hash $scarab
Remove-Item -Recurse -Force (Join-Path $Scratch 'cache') -ErrorAction SilentlyContinue
'done'
