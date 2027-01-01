param([string]$Exe="",[string]$Name="InsideRoute",[int]$Width=1344,[int]$Height=756,[switch]$Silent,[switch]$Stress,[switch]$Follow)
$ErrorActionPreference="Stop"
if($Name -notmatch "^[A-Za-z0-9_-]+$"){throw "Invalid test name"}
$root=Split-Path -Parent $PSScriptRoot
$project=Join-Path $root 'PVGAtlas\PVGAtlas.uproject'
$engine=if ($env:PVG_ENGINE) {$env:PVG_ENGINE} else {"$HOME\Epic Games\UE_5.9\Engine"}
$dir=Join-Path $root "Renders\$Name"
New-Item -ItemType Directory -Path $dir -Force | Out-Null
$log=Join-Path $dir "engine.log"
$opt=@("-RenderOffscreen","-windowed","-ResX=$Width","-ResY=$Height","-ForceRes","-unattended","-NoSplash","-NoVSync","-NoCrashDialog","-NoLiveCoding","-AtlasWalkTest","-AtlasWalkOut=$dir","-abslog=$log","-ExecCmds=au.GlobalVolume 0,t.MaxFPS 72")
if($Silent){$opt+="-NoSound"}
if($Stress){$opt+="-AtlasStressAudio"}
if($Follow){$opt+="-AtlasFollowTest"}
if(!$Exe){$Exe="$engine\Binaries\Win64\UnrealEditor-Cmd.exe";$opt=@($project,"-game")+$opt}
& $Exe @opt 2>&1 | Out-File "$dir\run.log" -Encoding utf8
$rc=$LASTEXITCODE
Select-String -Path $log -Pattern 'PVG_(AMBIENCE|WALK|BOARD|PLACE_CODES|STREAM)|Error: |Fatal error|Failed to compile Material' | Select-Object -Last 61 -ExpandProperty Line
$ok=(Select-String -Path $log -Pattern "PVG_WALK_DONE failures=0" -Quiet) -and (Select-String -Path $log -Pattern "PVG_WALK floors=.+faults=0" -Quiet)
if(!$ok){exit 2}
if(-not (Select-String -Path $log -Pattern 'PVG_PLACE_CODES tested=[1-9]\d+ faults=0' -Quiet)){exit 3}
if(Select-String -Path $log -Pattern 'Fatal error|Failed to compile Material|PVG_WALK_CHECK .+ FAIL|PVG_WALK_STOP' -Quiet){exit 4}
exit $rc
