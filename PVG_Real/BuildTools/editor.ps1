param([string]$Script='bake.py',[string]$Scope='all')
$ErrorActionPreference='Stop'
$root=Split-Path -Parent $PSScriptRoot
$project=Join-Path $root 'PVGAtlas\PVGAtlas.uproject'
$engine=if ($env:PVG_ENGINE) {$env:PVG_ENGINE} else {"$HOME\Epic Games\UE_5.9\Engine"}
$target=Join-Path $PSScriptRoot $Script
$log=Join-Path $root "Survey\$Script.log"
$env:PVG_SCOPE=$Scope
& "$engine\Binaries\Win64\UnrealEditor-Cmd.exe" "$project" -run=pythonscript "-script=$target" -AllowCommandletRendering -RenderOffscreen -unattended -NoSplash -NoSound -NoP4 -stdout -FullStdOutLogOutput -NoLogTimes -NoAssetRegistryCache -NoLiveCoding -NoCrashDialog 2>&1 | Out-File -Encoding utf8 $log
$exit=$LASTEXITCODE
Get-Content $log -Tail 19
exit $exit
