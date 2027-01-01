# Offline, fictional passenger announcements using local SAPI desktop voices.
$ErrorActionPreference="Stop"
$root=Split-Path -Parent $PSScriptRoot
$dir=Join-Path $root "Survey\Inside\Speech"
New-Item -ItemType Directory -Force -Path $dir|Out-Null
$lines=@(
 @("welcome","各位旅客，欢迎来到上海浦东国际机场。请妥善保管您的随身物品。","Welcome to Shanghai Pudong International Airport. Please keep your belongings with you at all times."),
 @("gate","各位旅客，请留意航班显示屏上的登机信息。祝您旅途愉快。","May we have your attention, please. Please check the flight information screens for your boarding gate. Have a pleasant journey."),
 @("bags","各位旅客，提取行李时，请核对行李牌，以免错拿。谢谢。","Passengers collecting baggage, please check your luggage tags before leaving the baggage claim area. Thank you."),
 @("hall","各位旅客，如需帮助，欢迎前往就近的问讯柜台。谢谢。","If you need assistance, please visit the nearest information desk. Thank you."),
 @("rail","列车即将出发，请站稳，扶好。","The train is departing. Please hold on."),
 @("path","各位旅客，使用自动步道时，请注意脚下，照看好同行的老人和儿童。","Please take care on the moving walkway. Give a helping hand to children and older passengers travelling with you.")
)
$voice=New-Object -ComObject SAPI.SpVoice
$installed=@($voice.GetVoices())
foreach($j in 0,1){
    $lang=@("zh","en")[$j]
    $match=@("Huihui","Zira")[$j]
    $actor=$installed | Where-Object {$_.GetDescription().Contains($match)}|Select-Object -First 1
    if(!$actor){throw "SAPI desktop speech pack missing ($match)"}
    $voice.Voice=$actor
    $voice.Rate=-1
    foreach($row in $lines){
        $file=Join-Path $dir ($row[0]+"_"+$lang+".wav")
        $stream=New-Object -ComObject SAPI.SpFileStream
        $stream.Format.Type=26
        $stream.Open($file,3,$false)
        try{
            $voice.AudioOutputStream=$stream
            [void]$voice.Speak($row[$j+1],0)
        }finally{
            $stream.Close()
        }
        Get-Item -LiteralPath $file | Select-Object Name,Length
    }
}
