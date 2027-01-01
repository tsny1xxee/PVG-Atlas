param([ValidateSet('WalkGround','WalkMetro','WalkBoard')][string]$Edition='WalkGround',[string]$Exe="")
$ErrorActionPreference="Stop"
$root=Split-Path -Parent $PSScriptRoot
if(!$Exe){$Exe=Join-Path $root "$Edition\Windows\PVGAtlas\Binaries\Win64\PVGAtlas.exe"}
if(!(Test-Path -LiteralPath $Exe)){throw "Application missing at $Exe"}
& "$PSScriptRoot\test.ps1" -Name "$($Edition)Views" -Exe $Exe
if($LASTEXITCODE){exit $LASTEXITCODE}
& "$PSScriptRoot\optionscheck.ps1" -Name "$($Edition)Settings" -Exe $Exe
if($LASTEXITCODE){exit $LASTEXITCODE}
& "$PSScriptRoot\walkcheck.ps1" -Name "$($Edition)Trip" -Exe $Exe
if($LASTEXITCODE){exit $LASTEXITCODE}
& "$PSScriptRoot\walkcheck.ps1" -Name "$($Edition)Guide" -Exe $Exe -Follow -Stress
if($LASTEXITCODE){exit $LASTEXITCODE}
& "$PSScriptRoot\render.ps1" -Set "$($Edition)Routes" -Views "101" -Guide S2_G171 -HUD -Routes -Exe $Exe
exit $LASTEXITCODE
