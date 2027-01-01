param([string]$Folder="Release",[int]$Jobs=4,[switch]$StageOnly)
$ErrorActionPreference='Stop'
if($Folder -notmatch "^[A-Za-z0-9_-]+$"){throw 'Invalid build name'}
$root=Split-Path -Parent $PSScriptRoot
$project=Join-Path $root 'PVGAtlas\PVGAtlas.uproject'
$engine=if($env:PVG_ENGINE){$env:PVG_ENGINE}else{"$HOME\Epic Games\UE_5.9\Engine"}
$dest=Join-Path $root $Folder
$log=Join-Path $root "Survey\package_$Folder.log"
New-Item -ItemType Directory -Force -Path $dest | Out-Null
# Keep process-local staging manifests together with this build's logs.
$buildId=Get-Date -Format 'yyyyMMdd_HHmmss_fff'
$env:uebp_LogFolder=Join-Path $root "Survey\UAT\$buildId"
$env:uebp_FinalLogFolder=$env:uebp_LogFolder
New-Item -ItemType Directory -Force -Path $env:uebp_LogFolder | Out-Null
$opt=@('BuildCookRun',"-project=$project",'-noP4','-platform=Win64','-clientconfig=Development','-build','-cook','-stage','-pak','-iostore','-compressed','-archive',"-archivedirectory=$dest",'-map=/Game/Airport/Pudong','-utf8output','-unattended','-nodebuginfo',"-ubtargs=-MaxParallelActions=$Jobs")
if($StageOnly){$opt=@($opt | Where-Object {$_ -ne '-build' -and $_ -ne '-cook'})+@('-skipcook','-skipbuild')}
& "$engine\Build\BatchFiles\RunUAT.bat" @opt 2>&1 | Out-File -Encoding utf8 $log
$rc=$LASTEXITCODE
Select-String -Path $log -Pattern "error |error:|Warning: Failed to compile Material|BUILD SUCCESSFUL|exitcode=|TOTAL TIME" | Select-Object -Last 15 -ExpandProperty Line
Get-Content $log -Tail 7
if($rc){exit $rc}
if(Select-String -Path $log -Pattern 'error X[0-9]{4}:|Failed to compile Material|Failed to compile shader' -Quiet){throw "A cooked shader failed. See $log"}
if(!(Test-Path "$dest\Windows\PVGAtlas.exe")){throw 'Missing application'}
if(!(Test-Path "$dest\Windows\PVGAtlas\Content\Paks\*.ucas")){throw 'Missing data'}
Write-Output "PVG PACKAGE READY $dest\Windows"
exit 0
