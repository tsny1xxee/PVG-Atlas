#include "Passenger.h"

namespace Passenger
{
// Boarding codes are exact matches before descriptions. Multi-word back-end IDs
// stay internal. ASCII entry works in both the cooked build and a game viewport.
void FWalk::BuildTerms()
{
    Terms.Reset(Spots.Num());
    for(int32 I=0;I<Spots.Num();++I){
        const auto& D=Spots[I];
        FString S,Prefix,Code;
        auto Push=[&S](const FString& Word){
            if(!Word.IsEmpty())S+=TEXT("|")+Word.ToUpper().Replace(TEXT(" "),TEXT(""));
        };
        auto Has=[&D](const TCHAR* Part){return D.Name.Contains(Part);};
        auto Alias=[&Push,&Has](const TCHAR* Part,const TCHAR* Word){if(Has(Part))Push(Word);};
        if(D.Kind==TEXT("gate")){
            if(!D.Key.Split(TEXT("_"),&Prefix,&Code))Code=D.Key;
            Push(Code);Push(Prefix+Code);Push(TEXT("GATE")+Code);
            for(const auto& Plane:Air.Paths)if(Plane.Destination==I){
                Push(TEXT("BOARD"));Push(TEXT("BOARDING"));Push(TEXT("登机中"));Push(TEXT("廊桥"));
                Push(Plane.Flight);Push(Plane.IATA);Push(Plane.City);
                FString Make,Model;
                if(Plane.Plane.Split(TEXT(" "),&Make,&Model)){
                    Push(Make);Push(Model.Replace(TEXT("-"),TEXT("")));
                    if(Make==TEXT("Boeing"))Push(TEXT("B")+Model.Replace(TEXT("-"),TEXT("")));
                }
                Push(Plane.Plane.Replace(TEXT("-"),TEXT("")));
                break;
            }
        }
        if(D.Kind==TEXT("door")||D.Kind==TEXT("exit")){
            Push(D.Key.Mid(2));Push(D.Key);
        }
        if(D.Kind==TEXT("belt")){
            Push(TEXT("BAG")+D.Key.Mid(4));Push(D.Key);
        }
        if(D.Kind==TEXT("island")){Push(D.Key);Push(TEXT("CHECKIN"));}
        if(D.Kind==TEXT("arrival")&&D.Key.Len()==4)Push(D.Key.Right(2));
        if(D.Kind==TEXT("eat"))Push(TEXT("FOOD"));
        if(D.Kind==TEXT("shop"))Push(TEXT("SHOP"));
        if(D.Kind==TEXT("wc")){Push(TEXT("WC"));Push(TEXT("TOILET"));}
        if(D.Kind==TEXT("train")){Push(TEXT("APM"));Push(TEXT("TRAIN"));}
        if(D.Key.StartsWith(TEXT("APM"))){
           Push(TEXT("SHUTTLE"));Push(TEXT("METRO"));Push(TEXT("捷运"));Push(TEXT("地铁"));
           if(D.Key==TEXT("APMS1H"))Push(TEXT("T1S1"));
           if(D.Key==TEXT("APMS2H"))Push(TEXT("T2S2"));
           if(D.Key==TEXT("APMT1"))Push(TEXT("S1T1"));
           if(D.Key==TEXT("APMT2"))Push(TEXT("S2T2"));
           if(D.Key==TEXT("APMS1G"))Push(TEXT("T1S1G"));
           if(D.Key==TEXT("APMS2G"))Push(TEXT("T2S2G"));
           if(D.Name.Contains(TEXT("扶梯")))Push(TEXT("ESCALATOR"));
           if(D.Name.Contains(TEXT("饮用水")))Push(TEXT("WATER"));
        }
        Alias(TEXT("问讯"),TEXT("INFO"));Alias(TEXT("医疗"),TEXT("MEDICAL"));
        Alias(TEXT("共享轮椅"),TEXT("WHEEL"));Alias(TEXT("安检"),TEXT("SECURITY"));
        if(D.Kind==TEXT("rest")){Push(TEXT("SEAT"));Push(TEXT("SIT"));Push(D.Key);}
        Alias(TEXT("婴幼儿"),TEXT("BABY"));Alias(TEXT("儿童"),TEXT("KIDS"));
        Alias(TEXT("母婴"),TEXT("BABY"));Alias(TEXT("充电"),TEXT("POWER"));
        Alias(TEXT("休息"),TEXT("REST"));Alias(TEXT("淋浴"),TEXT("SHOWER"));
        Alias(TEXT("更衣"),TEXT("CHANGE"));Alias(TEXT("地铁"),TEXT("METRO"));
        Alias(TEXT("磁浮"),TEXT("MAGLEV"));Alias(TEXT("捷运"),TEXT("APM"));
        Alias(TEXT("咖啡"),TEXT("COFFEE"));Alias(TEXT("行李寄存"),TEXT("LOCKER"));
        Alias(TEXT("失物"),TEXT("LOST"));Alias(TEXT("邮政"),TEXT("POST"));
        Alias(TEXT("银行"),TEXT("BANK"));Alias(TEXT("兑换"),TEXT("MONEY"));
        Alias(TEXT("鲸"),TEXT("WHALE"));Alias(TEXT("巴士"),TEXT("BUS"));
        Alias(TEXT("博物馆"),TEXT("MUSEUM"));Alias(TEXT("单车"),TEXT("BIKE"));
        Alias(TEXT("乒乓"),TEXT("PING"));Alias(TEXT("安静"),TEXT("QUIET"));
        Alias(TEXT("大飞机"),TEXT("C919"));Alias(TEXT("支线客机"),TEXT("ARJ21"));
        Alias(TEXT("五洲"),TEXT("WUZHOU"));Alias(TEXT("综合服务"),TEXT("INFO"));
        if(!D.Key.Contains(TEXT("amenity")))Push(D.Key.Replace(TEXT("_"),TEXT("")));
        Push(FString::Printf(TEXT("P%d"),D.Shot));
        Push(MenuTags[I].Left(2));Push(MenuTags[I]);
        FString Word;
        for(TCHAR C:D.Name){
            if((C>=TEXT('a')&&C<=TEXT('z'))||(C>=TEXT('A')&&C<=TEXT('Z'))||FChar::IsDigit(C))Word.AppendChar(FChar::ToUpper(C));
            else{Push(Word);Word.Reset();}
        }
        Push(Word);
        Terms.Add(S+TEXT("|"));
    }
}
void FWalk::UseQuery(const FString& Entered)
{
    // Read only letters, digits and Han characters from an explicit paste.
    // Nothing from the clipboard is logged or written to a save file.
    FString Line;
    for(TCHAR C:Entered.Left(60)){
        if(C=='\n'||C=='\r'||Line.Len()>=15)break;
        if(C>=0xff01&&C<=0xff5e)C-=0xfee0;
        if((C>='0'&&C<='9')||(C>='A'&&C<='Z')||(C>='a'&&C<='z')||(C>=0x3400&&C<=0x9fff))
            Line.AppendChar(FChar::ToUpper(C));
    }
    if(!Line.IsEmpty()){Query=Line;Search();}
}
void FWalk::Search()
{
    Finding=true;
    MenuItems.Reset();
    Hover=INDEX_NONE;
    if(Query.IsEmpty()){
        MenuItems=Pages[0];
        if(MenuItems.Num()>7)MenuItems.SetNum(7);
        Item=MenuItems.Num()?0:-1;
        return;
    }
    const FString Prefix=TEXT("|")+Query,Exact=Prefix+TEXT("|");
    bool ByName=false;
    for(TCHAR C:Query)if(C>=0x3400)ByName=true;
    TArray<double> Score;Score.SetNum(Spots.Num());
    for(int32 I=0;I<Spots.Num();++I){
        const auto& D=Spots[I];
        if(D.Kind==TEXT("view"))continue;
        auto& K=Terms[I];
        if(ByName){
            FString Name=D.Name.Replace(TEXT(" "),TEXT("")).Replace(TEXT("·"),TEXT("")).Replace(TEXT("/"),TEXT(""));
            if(!Name.Contains(Query)&&!K.Contains(Exact,ESearchCase::CaseSensitive))continue;
        }else if(!K.Contains(Prefix,ESearchCase::CaseSensitive))continue;
        double Weight=K.Contains(Exact,ESearchCase::CaseSensitive)?0.:20000.;
        if(D.Kind==TEXT("gate")&&K.StartsWith(Exact,ESearchCase::CaseSensitive))Weight-=9000.;
        else if(D.Kind==TEXT("belt")&&K.StartsWith(Exact,ESearchCase::CaseSensitive))Weight-=5000.;
        if(D.Floor!=Here)Weight+=180.;
        Weight+=V2::Distance(D.Pos,Pos);
        Score[I]=Weight;MenuItems.Add(I);
    }
    MenuItems.StableSort([&](int32 A,int32 B){return Score[A]<Score[B];});
    Item=MenuItems.Num()?0:-1;
}
}
