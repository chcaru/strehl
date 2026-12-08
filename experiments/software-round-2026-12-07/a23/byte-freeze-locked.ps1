# The byte-freeze test renders, so it holds render.lock (render-lock.ps1) and builds with -j 8.
#   pwsh byte-freeze-locked.ps1 -Log <log>
param([string]$Log)
. "$PSScriptRoot\render-lock.ps1"
Enter-RenderLock 'byte-freeze test'
try {
    Push-Location C:\strehl-wt\a23
    $env:NASM = "$env:LOCALAPPDATA\bin\NASM\nasm.exe"
    cargo test --release --locked -j 8 -p strehl-cli --test byte-freeze *> $Log
    "exit $LASTEXITCODE" | Add-Content $Log
    Pop-Location
} finally {
    Exit-RenderLock
}
