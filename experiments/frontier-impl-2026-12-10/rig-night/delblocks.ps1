# Lane rig-night4: delete scored block folders under caps\night4, one Remove-Item -LiteralPath per target.
param([string[]]$Ids)
foreach ($id in $Ids) {
    $p = Join-Path 'C:\strehl-scratch\impl\rig\caps\night4' $id
    if ($id -notmatch '^stack-\d+-\d+$') { "skipped (not a stack id): $id"; continue }
    if (Test-Path -LiteralPath $p) { Remove-Item -LiteralPath $p -Recurse -Force -Confirm:$false; "deleted $id" } else { "absent $id" }
}
