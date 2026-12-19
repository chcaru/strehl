$ErrorActionPreference = 'Continue'
powershell -NoProfile -ExecutionPolicy Bypass -File C:\strehl-scratch\impl\qf-hdrneg\scripts\build-head.ps1 -tag commit
Copy-Item C:\strehl-scratch\impl\wt\qf-hdrneg\target\release\examples\qf-hdrneg-export.exe C:\strehl-scratch\impl\qf-hdrneg\bin\commit-export.exe
python -I C:\strehl-scratch\impl\qf-hdrneg\scripts\exports.py C:\strehl-scratch\impl\qf-hdrneg\bin\commit-export.exe odd-commit 'moth:web' 'dragonfly:web'
"recheck exit $LASTEXITCODE"
