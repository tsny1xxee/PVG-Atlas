# Capture the released passenger views from one binary, independent of the editor.
param([string]$Exe="",[string]$Prefix="WalkBoard",
      [ValidateSet('Jet','JetNight','Day','Sunset','Night','Stations')]
      [string[]]$Groups=@('Jet','JetNight','Day','Sunset','Night','Stations'))
$ErrorActionPreference='Stop'
$root=Split-Path -Parent $PSScriptRoot
if(!$Exe){$Exe=Join-Path $root 'WalkBoard\Windows\PVGAtlas\Binaries\Win64\PVGAtlas.exe'}
if(!(Test-Path -LiteralPath $Exe -PathType Leaf)){throw "Expected Win64 application at $Exe"}
if($Prefix -notmatch '^[A-Za-z0-9_-]+$'){throw "Invalid set prefix"}
$viewsByGroup=@{
    Day=@{ Views='1756+1462+1600+1601+1672+1676+131+1210+2283+156+1983'; Settle=33; Minute=-1 }
    Sunset=@{ Views='100+156+1983+2283'; Settle=36; Minute=1045 }
    Night=@{ Views='2125+2286+2287+174+2301+2295+2307'; Settle=40; Minute=1277 }
    Stations=@{ Views='2286+2287+2288+2289+2290+2291+2292+2294+2295+2296+2298+2300+2301+2302+2303+2304+2305+2306+2307+2308+2310+170+171+174+176+100+101'; Settle=54; Minute=-1 }
    Jet=@{ Views='5000+5001+5002+5003+5004+5005+5006+5007+5008+5009+5010+5011+5012+5013+5014+5015+5017+5018+5025+5027+5030+5034+5040+5042+5045+5046+5047+5049+5050+5051+5054+5060+5063+5065+5067+5069+5074+5088+5108+5128+6003+6006+6007+6015+6063+6065+6069+6075+6079+6080+6081+6082+6083+6084+6085+6086+6087+6088+6089+6103+6195+6315+6316+6317+6318+6319'; Settle=39; Minute=-1 }
    JetNight=@{ Views='5000+5001+5003+5004+5005+5006+5007+5009+5010+5011+5014+5025+5049+5051+5054+5060+5065+5069+6075+6083+6086'; Settle=39; Minute=1277 }
}
foreach($group in $Groups){
    $set=$Prefix+$group
    $cfg=$viewsByGroup[$group]
    Write-Output "Capturing $set"
    & "$PSScriptRoot\render.ps1" -Set $set -Width 1920 -Height 1080 -Exe $Exe @cfg
    if($LASTEXITCODE){throw "Capture failed at $group"}
    $folder=Join-Path $root "Renders\$set"
    $log=Get-Content -LiteralPath "$folder\engine.log" -Encoding utf8 -Raw
    if($log -match 'Ensure condition failed|Error: |Fatal error|Failed to compile Material|PVG_PORTRAIT missing'){throw "Check the engine report at $folder"}
    $ids=@($cfg.Views -split '\+')
    if([regex]::Matches($log,'PVG_SHOT \d+ ').Count -ne $ids.Length){throw "Incorrect number of shots at $set"}
    foreach($id in $ids){
        $shot=Get-Item -LiteralPath "$folder\PVG_$id.png"
        if($shot.Length -lt 200000){throw "Check $shot"}
    }
    Write-Output "$set completed $($ids.Length) views"
}
