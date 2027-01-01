param([string]$Set="Check",[string]$Views="0+1+8",[int]$Time=0,[int]$Width=1600,[int]$Height=900,[int]$Settle=54,[string]$Exe="",[int]$Film=0,[int]$Step=2,[int]$First=0,[int]$Last=0,[switch]$Directory,[switch]$HUD,[switch]$AtlasMap,[switch]$Measure,[switch]$Fast,[string]$Guide="",[switch]$Routes,[switch]$Ride,[int]$SunMetres=0,[int]$SunSteps=0,[int]$Settings=-1,[int]$Minute=-1,[switch]$IndoorViews)
$ErrorActionPreference='Stop'
if($Set -notmatch "^[a-zA-Z0-9_-]+$" -or $Views -notmatch "^[0-9+]+$"){throw "Check view set name"}
$root=Split-Path -Parent $PSScriptRoot
$project=Join-Path $root 'PVGAtlas\PVGAtlas.uproject'
$engine=if ($env:PVG_ENGINE) {$env:PVG_ENGINE} else {"$HOME\Epic Games\UE_5.9\Engine"}
$out=Join-Path $root "Renders\$Set"
New-Item -ItemType Directory -Path $out -Force|Out-Null
$opt=@("-RenderOffscreen","-windowed","-ResX=$Width","-ResY=$Height","-ForceRes","-NoSound","-unattended","-NoSplash","-NoVSync","-NoCrashDialog","-NoLiveCoding","-AtlasViews=$Views","-AtlasSettle=$Settle","-AtlasTime=$Time","-AtlasOut=$out","-AtlasFilm=$Film","-AtlasFirst=$First","-AtlasLast=$Last","-abslog=$out\engine.log","-ExecCmds=r.ScreenPercentage 100")
if($Film -gt 0){$opt+=@("-AtlasStep=$Step","-Deterministic",("-FPS="+(30*($Step+1))))}
if($Ride){$opt+="-AtlasRide"}
if($Directory){$opt+="-AtlasDirectory"}
if($IndoorViews){$opt+="-AtlasIndoorViews"}
if($HUD){$opt+="-AtlasHUD"}
if($Settings -ge 0){$opt+="-AtlasSettings=$Settings"}
if($Minute -ge 0){$opt+="-AtlasMinute=$Minute"}
if($AtlasMap){$opt+="-AtlasMap"}
if($Measure){$opt+="-AtlasMeasure"}
if($Fast){$opt+="-AtlasFast"}
if($SunMetres -gt 0){$opt+="-AtlasSunMetres=$SunMetres"}
if($SunSteps -gt 0){$opt+="-AtlasSunSteps=$SunSteps"}
if($Guide){$opt+="-AtlasGuide=$Guide"}
if($Routes){$opt+="-AtlasRouteTest"}
if(!$Exe){$Exe="$engine\Binaries\Win64\UnrealEditor-Cmd.exe";$opt=@($project,"-game")+$opt}
& $Exe @opt 2>&1 | Out-File "$out\run.log" -Encoding utf8
$rc=$LASTEXITCODE
Select-String -Path "$out\engine.log" -Pattern "PVG_|Fatal error|Error: |Failed to compile Material" | Select-Object -Last 22 -ExpandProperty Line
Get-ChildItem $out -Filter "*.png" | Measure-Object -Property Length -Sum
if(-not(Select-String -Path "$out\engine.log" -Pattern "PVG_SEQUENCE_DONE" -Quiet)){exit 2}
if($Routes -and -not(Select-String -Path "$out\engine.log" -Pattern "PVG_ROUTE_CHECK ok=[1-9]\d+ failed=0" -Quiet)){exit 3}
exit $rc
