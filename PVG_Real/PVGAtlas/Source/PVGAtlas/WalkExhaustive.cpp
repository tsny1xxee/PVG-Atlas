#if WITH_EDITOR
#include "Passenger.h"
#include "Async/ParallelFor.h"
#include "HAL/ThreadSafeCounter.h"
#include "HAL/PlatformTime.h"

namespace Passenger
{
// Full directed origin/destination verification. All inputs are local, saved
// passenger polygons and public landmarks. Independent copies avoid touching
// world objects, the renderer or the audio mixer on worker threads.
bool AuditPassengerTrips(const FWalk& Source)
{
 if(!Source.Guide.Ready||Source.Spots.Num()<2)return false;
 int32 PoolSize=6;
 FParse::Value(FCommandLine::Get(),TEXT("AtlasWorkers="),PoolSize);
 PoolSize=FMath::Clamp(PoolSize,1,12);
 struct FCounts {int32 Fail=0,Pass=0,GoalCount=0,Sampled=0,Departures=0,WrongFlow=0;int64 Legs=0,Lines=0;int32 Zero=0,One=0,Two=0,Excess=0,Entries=0,WrongEntries=0,Belts=0,Returns=0,WrongReturns=0;double Metres=0.;};
 TArray<FCounts> Stats;Stats.SetNum(PoolSize);
 const double Begin=FPlatformTime::Seconds();
 const int32 N=Source.Spots.Num();
 FThreadSafeCounter Done,Next;
 UE_LOG(LogTemp,Display,TEXT("PVG_MATRIX_START stops=%d workers=%d"),N,PoolSize);
 ParallelFor(PoolSize,[&](int32 Which){
    FWalk W;
    W.Guide=Source.Guide;W.Floors=Source.Floors;W.Doors=Source.Doors;W.Spots=Source.Spots;
    W.Active=true;
    auto& Tot=Stats[Which];
    TArray<V2> Line;
    // Check the observed transitions independently of the route cost logic.
    auto Zone=[&](int32 Layer){
       const auto& Id=W.Floors[Layer].Id;
       return Id.StartsWith(TEXT("S1"))?1:Id.StartsWith(TEXT("S2"))?2:0;
    };
    const bool GatesOnly=FParse::Param(FCommandLine::Get(),TEXT("AtlasGatesOnly"));
    for(;;){
       const int32 End=Next.Increment()-1;
       if(End>=N)break;
       const auto& Goal=W.Spots[End];
       if(GatesOnly&&Goal.Kind!=TEXT("gate")&&Goal.Kind!=TEXT("belt"))continue;
       // A remote preview position prevents the normal close-enough message
       // from dismissing a destination before all starting points are checked.
       const int32 Ref=W.Spots.IndexOfByPredicate([&](const auto& S){return S.Floor!=Goal.Floor;});
       if(Ref<0){Tot.Fail+=N;continue;}
       W.Here=W.Spots[Ref].Floor;W.Pos=W.Spots[Ref].Pos;
       W.GuideTo(End,true);
       ++Tot.GoalCount;
       if(Goal.Kind==TEXT("gate")){
          ++Tot.Departures;
          if(!W.ValidateDeparture(End,GatesOnly))++Tot.WrongFlow;
          const bool West=Goal.Key.StartsWith(TEXT("S1_"))||Goal.Key.StartsWith(TEXT("T1_"));
          for(const auto& Entry:W.Spots){
             if(Entry.Kind!=TEXT("door")&&Entry.Kind!=TEXT("island"))continue;
             if(W.Floors[Entry.Floor].Id!=(West?TEXT("T13"):TEXT("T23")))continue;
             ++Tot.Entries;
             if(!W.ValidateDeparture(End,false,&Entry))++Tot.WrongEntries;
          }
       }
       if(Goal.Kind==TEXT("belt")){
          ++Tot.Belts;
          Tot.Returns+=W.CheckReclaim(End,Tot.WrongReturns,GatesOnly);
       }
       if(GatesOnly)continue;
       for(int32 Start=0;Start<N;++Start){
          const auto& S=W.Spots[Start];V2 P=S.Pos;
          int32 Level=S.Floor,Links=0,Trains=0,Descents=0;
          const int32 First=Zone(S.Floor),Last=Zone(Goal.Floor);
          const int32 Expected=(First==Last)?0:((First!=0&&Last!=0)?2:1);
          const bool Sample=(Start+End*7)%37==0;
          bool Success=false;
          if(Sample)++Tot.Sampled;
          while(Links++<38){
             int32 Door=INDEX_NONE;
             if(!W.Route(Level,P,Line,Door)||Line.IsEmpty()||!Line[0].Equals(P,.001))break;
             const auto& Floor=W.Floors[Level];
             ++Tot.Legs;
             bool Clean=true;
             for(int32 K=1;K<Line.Num();++K){
                ++Tot.Lines;Tot.Metres+=V2::Distance(P,Line[K]);
                if(!Floor.Clear(P,Line[K])||!Floor.Contains(Line[K])){Clean=false;break;}
                if(Sample){
                   Floor.Advance(P,Line[K]-P);
                   if(!P.Equals(Line[K],.002)){Clean=false;break;}
                }
                P=Line[K];
             }
             if(!Clean)break;
             if(Door<0){Success=Level==Goal.Floor&&P.Equals(Goal.Pos,.002);break;}
             if(!W.Doors.IsValidIndex(Door))break;
             const auto& D=W.Doors[Door];
             if(Level!=D.From||!P.Equals(D.P,.002)||!W.Floors[D.To].Contains(D.Q))break;
             if(D.Kind==TEXT("train"))++Trains;
             else if(W.Floors[D.To].Id.EndsWith(TEXT("B")))++Descents;
             Level=D.To;P=D.Q;
          }
          if(Success){
             if(Trains==0)++Tot.Zero;
             else if(Trains==1)++Tot.One;
             else if(Trains==2)++Tot.Two;
             if(Trains!=Expected||Descents>Expected+int32(W.Floors[Goal.Floor].Id.EndsWith(TEXT("B")))){
                if(++Tot.Excess<=12)UE_LOG(LogTemp,Error,TEXT("PVG_MATRIX_DETOUR %s -> %s expected=%d trains=%d platforms=%d"),*S.Key,*Goal.Key,Expected,Trains,Descents);
                Success=false;
             }
          }
          if(Success)++Tot.Pass;
          else if(++Tot.Fail<=8)
            UE_LOG(LogTemp,Error,TEXT("PVG_MATRIX_FAULT %s -> %s level=%s x=%.4f y=%.4f transfer=%d"),*S.Key,*Goal.Key,*W.Floors[Level].Id,P.X,P.Y,Links);
       }
       int32 Progress=Done.Increment();
       if(Progress%32==0||Progress==N)
         UE_LOG(LogTemp,Display,TEXT("PVG_MATRIX_STEP %d/%d sec=%.1f"),Progress,N,FPlatformTime::Seconds()-Begin);
    }
 },EParallelForFlags::Unbalanced);
 FCounts Tot;
 for(auto& S:Stats){
    Tot.GoalCount+=S.GoalCount;Tot.Fail+=S.Fail;Tot.Pass+=S.Pass;Tot.Legs+=S.Legs;
    Tot.Belts+=S.Belts;Tot.Returns+=S.Returns;Tot.WrongReturns+=S.WrongReturns;
    Tot.Entries+=S.Entries;Tot.WrongEntries+=S.WrongEntries;
    Tot.Zero+=S.Zero;Tot.One+=S.One;Tot.Two+=S.Two;Tot.Excess+=S.Excess;
    Tot.Departures+=S.Departures;Tot.WrongFlow+=S.WrongFlow;
    Tot.Lines+=S.Lines;Tot.Metres+=S.Metres;Tot.Sampled+=S.Sampled;
 }
 UE_LOG(LogTemp,Display,TEXT("PVG_DEPARTURE_CHECK gates=%d failed=%d"),Tot.Departures,Tot.WrongFlow);
 UE_LOG(LogTemp,Display,TEXT("PVG_ENTRY_CHECK journeys=%d failed=%d"),Tot.Entries,Tot.WrongEntries);
 UE_LOG(LogTemp,Display,TEXT("PVG_RETURN_CHECK belts=%d journeys=%d failed=%d"),Tot.Belts,Tot.Returns,Tot.WrongReturns);
 if(FParse::Param(FCommandLine::Get(),TEXT("AtlasGatesOnly")))return Tot.Departures>0&&Tot.WrongFlow==0&&Tot.WrongEntries==0&&Tot.WrongReturns==0;
 UE_LOG(LogTemp,Display,TEXT("PVG_MATRIX_RAIL local=%d direct=%d between=%d detours=%d"),Tot.Zero,Tot.One,Tot.Two,Tot.Excess);
 UE_LOG(LogTemp,Display,TEXT("PVG_MATRIX_DONE goals=%d origins=%d ok=%d failed=%d traversed=%d legs=%lld lines=%lld metres=%.0f sec=%.1f"),
    Tot.GoalCount,N,Tot.Pass,Tot.Fail,Tot.Sampled,Tot.Legs,Tot.Lines,Tot.Metres,FPlatformTime::Seconds()-Begin);
 return Tot.WrongFlow==0&&Tot.WrongEntries==0&&Tot.WrongReturns==0&&Tot.Fail==0&&Tot.Pass==N*N&&Tot.GoalCount==N;
}
}
#endif
