param([string]$Exe="",[string]$Name="GroundQA",[int]$Width=1600,[int]$Height=900,[switch]$Quick,[switch]$NoShots)
$ErrorActionPreference="Stop"
if($Name -notmatch "^[A-Za-z0-9_-]+$"){throw "Invalid test name"}
$root=Split-Path -Parent $PSScriptRoot
$project=Join-Path $root 'PVGAtlas\PVGAtlas.uproject'
$engine=if ($env:PVG_ENGINE) {$env:PVG_ENGINE} else {"$HOME\Epic Games\UE_5.9\Engine"}
$dir=Join-Path $root "Renders\$Name"
New-Item -ItemType Directory -Path $dir -Force | Out-Null
$log=Join-Path $dir "engine.log"
$samples=Join-Path $root "Survey\Inside\GroundSamples.bin"
$opt=@("-windowed","-RenderOffscreen","-ResX=$Width","-ResY=$Height","-ForceRes","-unattended","-NoSplash","-NoVSync","-NoCrashDialog","-NoLiveCoding","-AtlasIgnoreSettings","-Deterministic","-FPS=60","-AtlasGroundTest","-abslog=$log","-ExecCmds=au.GlobalVolume 0")
if(!$NoShots){$opt+="-AtlasWalkOut=$dir"}
if(!$Quick){
    if(!(Test-Path -LiteralPath $samples)){throw 'Run BuildTools/ground_samples.py first.'}
    $opt+="-AtlasGroundSamples=$samples"
}
if(!$Exe){$Exe="$engine\Binaries\Win64\UnrealEditor-Cmd.exe";$opt=@($project,"-game")+$opt}
& $Exe @opt 2>&1 | Out-File "$dir\run.log" -Encoding utf8
$rc=$LASTEXITCODE
Select-String -Path $log -Pattern 'PVG_(GROUND |FOOT |SITE |SURFACE |MISS |DOOR |COMPLETE |DYNAMICS )|Error: |Fatal error|Failed to compile Material' | Select-Object -Last 102 -ExpandProperty Line
Write-Output "Ground checks passed: $((Select-String -Path $log -Pattern 'PVG_FOOT .+ PASS').Count)"
if(!(Select-String -Path $log -Pattern 'PVG_COMPLETE failures=0' -Quiet)){exit 2}
if(!$Quick -and !(Select-String -Path $log -Pattern 'PVG_SURFACE samples=[1-9][0-9]+ errors=0' -Quiet)){exit 3}
if(Select-String -Path $log -Pattern 'Fatal error|Error: |Failed to compile Material|PVG_FOOT .+ FAIL|Ensure condition failed' -Quiet){exit 4}
exit $rc
