param([ValidateRange(1,12)][int]$Workers=6,[switch]$GatesOnly)
$ErrorActionPreference='Stop'
$root=Split-Path -Parent $PSScriptRoot
$project=Join-Path $root 'PVGAtlas\PVGAtlas.uproject'
$engine=if ($env:PVG_ENGINE) {$env:PVG_ENGINE} else {"$HOME\Epic Games\UE_5.9\Engine"}
$log=Join-Path $root 'Survey\Inside\AllPairs.log'
if($GatesOnly){$log=Join-Path $root 'Survey\Inside\GateDirections.log'}
$opts=@($project,'-game','-nullrhi','-unattended','-NoSplash','-NoSound','-NoLiveCoding','-NoP4','-NoCrashDialog','-NoThreadTimeout','-AtlasCheckAllPairs',"-AtlasWorkers=$Workers","-abslog=$log")
if($GatesOnly){$opts+='-AtlasGatesOnly'}
& "$engine\Binaries\Win64\UnrealEditor-Cmd.exe" @opts 2>&1 | Out-File (Join-Path $root 'Survey\Inside\AllPairs_run.log') -Encoding utf8
$rc=$LASTEXITCODE
Select-String -Path $log -Pattern 'PVG_MATRIX_|Fatal error|Error:' | Select-Object -Last 8 -ExpandProperty Line
if($rc){exit $rc}
Select-String -Path $log -Pattern 'PVG_DEPARTURE_CHECK|PVG_ENTRY_CHECK|PVG_RETURN_CHECK|PVG_RETURN .*|PVG_DEPARTURE .+ FAIL' | Select-Object -Last 10 -ExpandProperty Line
if(-not(Select-String -Path $log -Pattern 'PVG_DEPARTURE_CHECK gates=257 failed=0' -Quiet)){throw "Incorrect departure flow"}
if(-not(Select-String -Path $log -Pattern 'PVG_ENTRY_CHECK journeys=[1-9]\d+ failed=0' -Quiet)){throw "Departure from door or check-in island failed"}
if(-not(Select-String -Path $log -Pattern 'PVG_RETURN_CHECK belts=44 journeys=[1-9]\d+ failed=0' -Quiet)){throw "Wrong arrival flow"}
if($GatesOnly){exit 0}
if(-not(Select-String -Path $log -Pattern 'PVG_MATRIX_RAIL .+detours=0' -Quiet)){throw "Unexpected rail detour"}
$report=Select-String -Path $log -Pattern 'PVG_MATRIX_DONE goals=(\d+) origins=(\d+) ok=(\d+) failed=0 ' | Select-Object -Last 1
if(!$report){throw 'No successful route report'}
$g=$report.Matches[0].Groups
if([int]$g[1].Value -ne [int]$g[2].Value -or [int]$g[1].Value*[int]$g[2].Value -ne [int]$g[3].Value){throw 'Unexpected route count'}
