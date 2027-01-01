param([string]$Exe="",[string]$Name="BoardQA",[int]$Width=1600,[int]$Height=900,[switch]$NoShots)
$ErrorActionPreference="Stop"
if($Name -notmatch "^[A-Za-z0-9_-]+$"){throw "Invalid test name"}
$root=Split-Path -Parent $PSScriptRoot
$project=Join-Path $root 'PVGAtlas\PVGAtlas.uproject'
$engine=if ($env:PVG_ENGINE) {$env:PVG_ENGINE} else {"$HOME\Epic Games\UE_5.9\Engine"}
$dir=Join-Path $root "Renders\$Name"
New-Item -ItemType Directory -Path $dir -Force | Out-Null
$log=Join-Path $dir "engine.log"
$opt=@("-windowed","-RenderOffscreen","-ResX=$Width","-ResY=$Height","-ForceRes","-unattended","-NoSplash","-NoVSync","-NoCrashDialog","-NoLiveCoding","-AtlasIgnoreSettings","-Deterministic","-FPS=60","-AtlasBoardTest","-abslog=$log","-ExecCmds=au.GlobalVolume 0")
if(!$NoShots){$opt+="-AtlasWalkOut=$dir"}
if(!$Exe){$Exe="$engine\Binaries\Win64\UnrealEditor-Cmd.exe";$opt=@($project,"-game")+$opt}
& $Exe @opt 2>&1 | Out-File "$dir\run.log" -Encoding utf8
$rc=$LASTEXITCODE
Select-String -Path $log -Pattern 'PVG_(BOARD|WALK |GROUND |SHUTTLE)|Fatal error|Error: |Failed to compile Material' |Select-Object -Last 7 -ExpandProperty Line
Write-Output "Journey checks passed: $((Select-String -Path $log -Pattern 'PVG_BOARD_RUN .+ PASS').Count)"
if(!(Select-String -Path $log -Pattern 'PVG_BOARD_DONE failures=0 .*runs=143' -Quiet)){exit 2}
if(Select-String -Path $log -Pattern 'Fatal error|Error: |Failed to compile Material|PVG_BOARD_FAIL|Ensure condition failed|Set new viewmode: (Lit_DetailLighting|ShaderComplexity)' -Quiet){exit 4}
exit $rc
