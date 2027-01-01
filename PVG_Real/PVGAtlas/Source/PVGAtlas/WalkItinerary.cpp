#include "Passenger.h"

namespace Passenger
{
// Test the first public departure passage and the shuttle compartment
// independently of the weighted route planner. Coordinates are local to the
// visual model. These checks describe the authored itinerary only.
bool FWalk::ValidateDeparture(int32 Dest,bool LogPaths,const FDestination* StartAt) const
{
 if(Dest!=Guide.Target||!Spots.IsValidIndex(Dest))return false;
 const auto& S=Spots[Dest];
 const bool West=S.Key.StartsWith(TEXT("T1_"))||S.Key.StartsWith(TEXT("S1_"));
 const bool Remote=S.Key.StartsWith(TEXT("S"));
 const FDestination* Origin=StartAt?StartAt:Spots.FindByPredicate([&](const auto& P){return P.Shot==(West?100:101);});
 if(!Origin||S.Kind!=TEXT("gate"))return false;
 const auto Code=S.Key.Mid(3);
 const int32 N=FCString::Atoi(*Code);
 const bool Intl=Code.StartsWith(TEXT("G"))||Code.StartsWith(TEXT("D"))||
     (West&&!Remote&&((N>=16&&N<=32)||(N>=208&&N<=216)));
 const int32 Wanted=Intl?2:1;
 int32 Level=Origin->Floor,Trains=0,Passage=0,TrainFlow=0,Entry=0,Landing=0;
 V2 P=Origin->Pos;bool Arrived=false,LineMatch=true;
 FString Description;
 for(int32 Leg=0;Leg<36;++Leg){
    TArray<V2> Steps;int32 Ref=INDEX_NONE;
    if(!Route(Level,P,Steps,Ref)||Steps.IsEmpty())break;
    if(Level==Origin->Floor&&Passage==0){
       const double X=West?-208.:469.;
       for(int32 K=1;K<Steps.Num();++K){
          const auto A=Steps[K-1],B=Steps[K];
          if((West?(A.X>=X&&B.X<X):(A.X<=X&&B.X>X))){
             double Along=FMath::Lerp(A.Y,B.Y,(X-A.X)/(B.X-A.X));
             if(FMath::Abs(Along-(West?1519.:1518.))<(West?21.01:19.01))Passage=1;
             if(FMath::Abs(Along-(West?1324.:1349.))<(West?24.01:27.51))Passage=2;
             break;
          }
       }
    }
    if(Ref<0){Arrived=Level==S.Floor&&Steps.Last().Equals(S.Pos,.002);break;}
    if(!Doors.IsValidIndex(Ref))break;
    const auto& D=Doors[Ref];
    if(LogPaths)Description+=Floors[Level].Id+TEXT(" / ")+D.Name+TEXT(" | ");
    if(D.Kind==TEXT("train")){
       ++Trains;TrainFlow=D.Name.Contains(TEXT("国际"))?2:1;
       LineMatch&=Floors[D.From].Id==(West?TEXT("T1B"):TEXT("T2B"))&&Floors[D.To].Id==(West?TEXT("S1B"):TEXT("S2B"));
    }else{
       if(Floors[D.To].Id==(West?TEXT("T1B"):TEXT("T2B"))&&D.DepartureLink)Entry=D.Flow;
       if(Floors[D.From].Id==(West?TEXT("S1B"):TEXT("S2B"))&&D.DepartureLink)Landing=D.Flow;
    }
    Level=D.To;P=D.Q;
 }
 const bool Ok=Arrived&&Passage==Wanted&&LineMatch&&
    (Remote?(Trains==1&&Entry==Wanted&&TrainFlow==Wanted&&Landing==Wanted):(Trains==0));
 if(!Ok||LogPaths){
    UE_LOG(LogTemp,Display,TEXT("PVG_DEPARTURE %s %s desired=%d passage=%d count=%d boarding=%d cabin=%d exit=%d from=%s %s"),
       *S.Key,Ok?TEXT("PASS"):TEXT("FAIL"),Wanted,Passage,Trains,Entry,TrainFlow,Landing,*Origin->Key,*Description);
 }
 return Ok;
}
}

namespace Passenger
{
int32 FWalk::CheckReclaim(int32 Target,int32& Wrong,bool LogPaths) const
{
 if(Target!=Guide.Target||!Spots.IsValidIndex(Target)){++Wrong;return 0;}
 const auto& Goal=Spots[Target];
 const int32 Belt=FCString::Atoi(*Goal.Key.Mid(4));
 const bool West=Belt<=19;
 const bool Int=Belt>=9&&Belt<=33;
 const int32 Desired=Int?2:1;
 const FString Station=West?TEXT("T1B"):TEXT("T2B");
 const FString Platform=West?TEXT("S1B"):TEXT("S2B");
 const FString Hall=(!West&&Int)?TEXT("T2M"):TEXT("Mid");
 int32 Checked=0;
 for(const auto& Origin:Spots){
    if(!Origin.Key.StartsWith(West?TEXT("S1"):TEXT("S2")))continue;
    if(Origin.Kind!=TEXT("gate")&&Origin.Kind!=TEXT("arrivegate"))continue;
    if((Origin.Kind==TEXT("arrivegate")||Origin.Key.Contains(TEXT("_G")))!=Int)continue;
    ++Checked;
    int32 Level=Origin.Floor,N=0,Cabin=0,Exit=0;bool WrongLine=false,Done=false;
    V2 P=Origin.Pos;
    FString Legs;
    for(int32 Leg=0;Leg<32;++Leg){
       TArray<V2> Steps;int32 Ref=INDEX_NONE;
       if(!Route(Level,P,Steps,Ref)||Steps.IsEmpty())break;
       if(Ref<0){Done=Level==Goal.Floor&&Steps.Last().Equals(Goal.Pos,.002);break;}
       if(!Doors.IsValidIndex(Ref))break;
       const auto& D=Doors[Ref];
       Legs+=Floors[Level].Id+TEXT(" / ")+D.Name+TEXT(" | ");
       if(D.Kind==TEXT("train")){
          ++N;Cabin=D.Name.Contains(TEXT("国际"))?2:1;
          WrongLine|=Floors[D.From].Id!=Platform||Floors[D.To].Id!=Station;
       }else if(Floors[D.From].Id==Station&&Floors[D.To].Id==Hall&&D.Name.Contains(TEXT("到达")))Exit=D.Flow;
       Level=D.To;P=D.Q;
    }
    const bool Pass=Done&&!WrongLine&&N==1&&Cabin==Desired&&Exit==Desired;
    if(!Pass)++Wrong;
    if((!Pass&&Wrong<=12)||(LogPaths&&Origin.Key==TEXT("S2_G171")&&Belt==28)){
       UE_LOG(LogTemp,Display,TEXT("PVG_RETURN %s %s %s desired=%d trains=%d cabin=%d arrivals=%d %s"),
          *Origin.Key,*Goal.Key,Pass?TEXT("PASS"):TEXT("FAIL"),Desired,N,Cabin,Exit,*Legs);
    }
 }
 if(!Checked)++Wrong;
 return Checked;
}
}
