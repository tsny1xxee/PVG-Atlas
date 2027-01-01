param([string]$Exe="",$Only="")
$ErrorActionPreference='Stop'
$root=Split-Path -Parent $PSScriptRoot
if(!$Exe){$Exe=Join-Path $root 'Walk\Windows\PVGAtlas\Binaries\Win64\PVGAtlas.exe'}
$folder=Join-Path $root 'Survey\Inside'
$spots=Get-Content (Join-Path $folder 'Index.json') -Raw -Encoding utf8 | ConvertFrom-Json
$checks=[ordered]@{'Start'='pa_welcome';'belt28'='pa_bags';'Wuzhou'='pa_path';'S2_G171'='pa_gate';'Porcelain'=''}
foreach($name in $checks.Keys){
    if($Only -and $Only -ne $name){continue}
    $shot=($spots|Where-Object id -eq $name).shot
    if(!$shot){throw "Unknown starting position $name"}
    $log=Join-Path $folder "Notice_$name.log"
    $opt=@('-RenderOffscreen','-windowed','-ResX=880','-ResY=495','-ForceRes','-unattended','-NoSplash','-NoVSync','-NoCrashDialog','-NoLiveCoding','-AtlasFast',"-AtlasStart=$shot",'-seconds=33',"-abslog=$log",'-ExecCmds=au.GlobalVolume 0,t.MaxFPS 30')
    & $Exe @opt 2>&1 | Out-Null
    if($LASTEXITCODE){throw "Application exit $LASTEXITCODE at $name"}
    $text=Get-Content -LiteralPath $log -Raw -Encoding utf8
    if($text -notmatch "PVG_ENTER $shot \S+ $name " -or $text -notmatch 'PVG_AMBIENCE PCM=17' -or $text -notmatch 'LogExit: Exiting'){throw "Launch failed at $name"}
    $lines=[regex]::Matches($text,'PVG_NOTICE (pa_\w+)')
    $actual=($lines|ForEach-Object {$_.Groups[1].Value}) -join ','
    if($actual -ne $checks[$name]){throw "Unexpected announcement for $name [$actual]"}
    Write-Output "NOTICE $name [$actual] PASS"
}
