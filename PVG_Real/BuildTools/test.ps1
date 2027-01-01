param([string]$Exe="",[string]$Name="Editor",[int]$Width=1366,[int]$Height=768)
$ErrorActionPreference='Stop'
if($Name -notmatch '^[a-zA-Z0-9_-]+$'){throw "Invalid check name"}
$root=Split-Path -Parent $PSScriptRoot
$project=Join-Path $root 'PVGAtlas\PVGAtlas.uproject'
$engine=if ($env:PVG_ENGINE) {$env:PVG_ENGINE} else {"$HOME\Epic Games\UE_5.9\Engine"}
$log=Join-Path $root "Survey\test_$Name.log"
$opt=@("-RenderOffscreen","-windowed","-ResX=$Width","-ResY=$Height","-ForceRes","-NoSound","-unattended","-NoSplash","-NoVSync","-NoCrashDialog","-NoLiveCoding","-AtlasSelfTest","-abslog=$log","-ExecCmds=t.MaxFPS 45")
if(!$Exe){$Exe="$engine\Binaries\Win64\UnrealEditor-Cmd.exe";$opt=@($project,"-game")+$opt}
& $Exe @opt 2>&1 | Out-Null
$rc=$LASTEXITCODE
Select-String -Path $log -Pattern "PVG_|Fatal error|Error: |Failed to compile Material" | Select-Object -Last 38 -ExpandProperty Line
if(-not(Select-String -Path $log -Pattern "PVG_CHECK_DONE failures=0" -Quiet)){exit 2}
exit $rc
