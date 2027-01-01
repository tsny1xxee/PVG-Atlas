param([string]$Exe="",[string]$Name="OptionsQA",[int]$Width=1600,[int]$Height=900,[switch]$Single)
$ErrorActionPreference="Stop"
if($Name -notmatch "^[A-Za-z0-9_-]+$"){throw "Invalid test name"}
$root=Split-Path -Parent $PSScriptRoot
$project=Join-Path $root 'PVGAtlas\PVGAtlas.uproject'
$engine=if ($env:PVG_ENGINE) {$env:PVG_ENGINE} else {"$HOME\Epic Games\UE_5.9\Engine"}
$dir=Join-Path $root "Renders\$Name"
New-Item -ItemType Directory -Path $dir -Force | Out-Null
$options=@("-RenderOffscreen","-windowed","-ResX=$Width","-ResY=$Height","-ForceRes","-unattended","-NoSplash","-NoVSync","-NoCrashDialog","-NoLiveCoding","-AtlasOptionsTest","-AtlasOptionsOut=$dir","-Deterministic","-FPS=60","-ExecCmds=au.GlobalVolume 0")
if(!$Exe){$Exe="$engine\Binaries\Win64\UnrealEditor-Cmd.exe";$options=@($project,"-game")+$options}
$failed=$false
foreach ($pass in @("test","restart")){
    if($pass -eq "restart" -and $Single){break}
    $log=Join-Path $dir "$pass.log"
    $opt=$options+@("-abslog=$log")
    if($pass -eq "restart"){$opt+="-AtlasReloadTest"}
    & $Exe @opt 2>&1 | Out-File "$dir\$pass.stdout.log" -Encoding utf8
    if($LASTEXITCODE){$failed=$true}
    $lines=Select-String -Path $log -Pattern 'PVG_OPTIONS .+ PASS' 
    Write-Output "$pass passed $($lines.Count)"
    Select-String -Path $log -Pattern 'PVG_(OPTIONS .+ FAIL|OPTIONS_DONE|MOTION)|Error: |Fatal error|Failed to compile Material' | Select-Object -Last 21 -ExpandProperty Line
    if(!(Select-String -Path $log -Pattern "PVG_OPTIONS_DONE failures=0" -Quiet)){$failed=$true}
}
if($failed){exit 2}
exit 0
