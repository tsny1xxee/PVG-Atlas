param([string]$Exe="",[string]$FFmpeg="ffmpeg",[string]$Set="MetroFilm",[int]$Width=1920,[int]$Height=1080,
      [string]$Output="",[switch]$EncodeOnly)
$ErrorActionPreference="Stop"
if($Set -notmatch "^[A-Za-z0-9_-]+$"){throw "Invalid capture name"}
$root=Split-Path -Parent $PSScriptRoot
$dir=Join-Path $root "Renders\$Set"
$exePath=if($Exe){$Exe}else{Join-Path $root "WalkMetro\Windows\PVGAtlas\Binaries\Win64\PVGAtlas.exe"}
if(!$Output){$Output=Join-Path $root 'WalkMetro\T1到S1实机漫游.mp4'}
$log=Join-Path $dir "engine.log"
if(!$EncodeOnly){
    if(!(Test-Path -LiteralPath $exePath -PathType Leaf)){throw "Missing application $exePath"}
    New-Item -ItemType Directory -Path $dir -Force | Out-Null
    if(Get-ChildItem -LiteralPath $dir -Filter 'ride_*.png' -File | Select-Object -First 1){throw "Select a fresh -Set or reuse frames with -EncodeOnly"}
    $opts=@("-windowed","-RenderOffscreen","-ResX=$Width","-ResY=$Height","-ForceRes","-unattended","-NoSplash","-NoVSync","-NoCrashDialog","-NoLiveCoding","-AtlasIgnoreSettings","-Deterministic","-FPS=30","-AtlasMetroTest","-AtlasMetroFilm","-AtlasWalkOut=$dir","-abslog=$log","-NoSound")
    & $exePath @opts 2>&1 | Out-File "$dir\run.log" -Encoding utf8
    if($LASTEXITCODE){throw "Game exit code $LASTEXITCODE"}
}
$last=Select-String -LiteralPath $log -Pattern 'PVG_FILM_DONE frames=(\d+) faults=0' | Select-Object -Last 1
if(!$last -or !(Select-String -LiteralPath $log -Pattern 'PVG_METRO film-end PASS' -Quiet)){throw "Incomplete render. Check $log"}
$frames=[int]$last.Matches[0].Groups[1].Value
$all=@(Get-ChildItem -LiteralPath $dir -File -Filter 'ride_*.png' | Sort-Object Name)
if($all.Length -ne $frames){throw "Expected $frames frames, found $($all.Length)"}
for($i=0;$i -lt $frames;$i++){
    if($all[$i].Name -ne ('ride_{0:D5}.png' -f $i) -or $all[$i].Length -lt 18000){throw "Check frame $i"}
}
New-Item -ItemType Directory -Force -Path (Split-Path -Parent $Output) | Out-Null
& $FFmpeg -hide_banner -loglevel error -y -framerate 30 -i "$dir\ride_%05d.png" -an -c:v libx264 -preset fast -crf 17 -pix_fmt yuv420p -movflags +faststart -metadata "title=浦东机场 · T1 到 S1 旅客捷运" $Output
if($LASTEXITCODE){throw 'Video encoding failed'}
& $FFmpeg -hide_banner -v error -xerror -i $Output -f null -
if($LASTEXITCODE){throw 'Video decoding failed'}
$evidence=[ordered]@{frames=$frames;fps=30;seconds=[Math]::Round($frames/30,3);width=$Width;height=$Height;source=(Get-FileHash -LiteralPath $exePath).Hash;name=(Split-Path -Leaf $Output);sha256=(Get-FileHash -LiteralPath $Output).Hash;bytes=(Get-Item -LiteralPath $Output).Length}
$evidence | ConvertTo-Json | Set-Content -LiteralPath "$root\Survey\Inside\MetroFilm.json" -Encoding UTF8
$evidence
