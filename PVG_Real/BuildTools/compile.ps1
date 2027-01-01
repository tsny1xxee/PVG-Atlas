param([string]$Target="PVGAtlasEditor")
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot -Parent
$project=Join-Path $root 'PVGAtlas\PVGAtlas.uproject'
$engine=if ($env:PVG_ENGINE) {$env:PVG_ENGINE} else {"$HOME\Epic Games\UE_5.9\Engine"}
$log=Join-Path $root "Survey\compile_$Target.log"
& "$engine\Build\BatchFiles\Build.bat" $Target Win64 Development "-Project=$project" -MaxParallelActions=5 -WaitMutex -NoHotReloadFromIDE 2>&1 | Out-File -FilePath $log -Encoding utf8
$rc=$LASTEXITCODE
Get-Content -LiteralPath $log -Tail 35
exit $rc
