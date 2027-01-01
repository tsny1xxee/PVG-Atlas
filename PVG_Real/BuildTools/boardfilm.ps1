param([string]$Exe="",[string]$FFmpeg="ffmpeg",[string]$Set="BoardFilm",[int]$Width=1920,[int]$Height=1080,
      [string]$Output="",[switch]$EncodeOnly,[switch]$Through)
$ErrorActionPreference="Stop"
if($Through -and !$PSBoundParameters.ContainsKey('Set')){$Set='ThroughFilm'}
$stem=if($Through){'ThroughFilm'}else{'BoardFilm'}
$title=if($Through){'浦东机场 · 从 T1 乘捷运到 S1 登机'}else{'浦东机场 · 登机廊桥与客舱选座'}
if($Set -notmatch "^[A-Za-z0-9_-]+$"){throw "Invalid capture name"}
$root=Split-Path -Parent $PSScriptRoot
$dir=Join-Path $root "Renders\$Set"
$exePath=if($Exe){$Exe}else{Join-Path $root "WalkBoard\Windows\PVGAtlas\Binaries\Win64\PVGAtlas.exe"}
if(!$Output){
    $file=if($Through){'T1经捷运到S1登机.mp4'}else{'从登机口到靠窗座位.mp4'}
    $Output=Join-Path $root "WalkBoard\$file"
}
$log=Join-Path $dir "engine.log"
if(!$EncodeOnly){
    if(!(Test-Path -LiteralPath $exePath -PathType Leaf)){throw "Missing application $exePath"}
    New-Item -ItemType Directory -Path $dir -Force | Out-Null
    if(Get-ChildItem -LiteralPath $dir -Filter 'board_*.png' -File | Select-Object -First 1){throw "Select a fresh -Set or reuse frames with -EncodeOnly"}
    $opts=@("-windowed","-RenderOffscreen","-ResX=$Width","-ResY=$Height","-ForceRes","-unattended","-NoSplash","-NoVSync","-NoCrashDialog","-NoLiveCoding","-AtlasIgnoreSettings","-Deterministic","-FPS=30","-AtlasBoardTest","-AtlasBoardFilm","-AtlasWalkOut=$dir","-abslog=$log","-NoSound")
    if($Through){$opts+='-AtlasThroughFilm'}
    & $exePath @opts 2>&1 | Out-File "$dir\run.log" -Encoding utf8
    if($LASTEXITCODE){throw "Game exit code $LASTEXITCODE"}
}
$last=Select-String -LiteralPath $log -Pattern 'PVG_BOARD_FILM_DONE frames=(\d+) faults=0' | Select-Object -Last 1
if(!$last -or !(Select-String -LiteralPath $log -Pattern 'PVG_BOARD_DONE failures=0' -Quiet)){throw "Incomplete render. Check $log"}
$complete=Select-String -LiteralPath $log -Pattern 'PVG_THROUGH frame=\d+ seat=6A gate=H105' -Quiet
if([bool]$Through -ne [bool]$complete){throw 'Unexpected destination. Check -Through and the selected capture.'}
$frames=[int]$last.Matches[0].Groups[1].Value
$all=@(Get-ChildItem -LiteralPath $dir -File -Filter 'board_*.png' | Sort-Object Name)
if($all.Length -ne $frames){throw "Expected $frames frames, found $($all.Length)"}
for($i=0;$i -lt $frames;$i++){
    if($all[$i].Name -ne ('board_{0:D5}.png' -f $i) -or $all[$i].Length -lt 18000){throw "Check frame $i"}
}
New-Item -ItemType Directory -Force -Path (Split-Path -Parent $Output) | Out-Null
& $FFmpeg -hide_banner -loglevel error -y -framerate 30 -i "$dir\board_%05d.png" -an -c:v libx264 -preset fast -crf 17 -pix_fmt yuv420p -movflags +faststart -metadata "title=$title" $Output
if($LASTEXITCODE){throw 'Video encoding failed'}
& $FFmpeg -hide_banner -v error -xerror -i $Output -f null -
if($LASTEXITCODE){throw 'Video decoding failed'}
$evidence=[ordered]@{frames=$frames;fps=30;seconds=[Math]::Round($frames/30,3);width=$Width;height=$Height;source=(Get-FileHash -LiteralPath $exePath).Hash;name=(Split-Path -Leaf $Output);sha256=(Get-FileHash -LiteralPath $Output).Hash;bytes=(Get-Item -LiteralPath $Output).Length}
$evidence | ConvertTo-Json | Set-Content -LiteralPath "$root\Survey\Inside\$stem.json" -Encoding UTF8
$evidence
