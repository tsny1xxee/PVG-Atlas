#include "Passenger.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Misc/Crc.h"
#include "HAL/PlatformTime.h"

namespace Passenger
{
static double Cross2(V2 A,V2 B){return A.X*B.Y-A.Y*B.X;}
static int32 BinOf(double Y){return FMath::FloorToInt(Y*.125);}
void FGuide::StopFollow()
{
 Following=false;Pace=LookTime=AtEnd=0.;Level=INDEX_NONE;
}
void FGuide::Reset()
{
 StopFollow();
 Target=Leg=Level=ConnectFlight=INDEX_NONE;SatelliteFlow=ArrivalStation=ArrivalFlow=0;Distance=0.;LastUpdate=-100.;Pending=false;
 Line.Reset();Open.Reset();
}

bool FWalk::ReadRoutes(const FString& Doc)
{
 const double Begin=FPlatformTime::Seconds();
 FGuide& G=Guide;
 TArray<uint8> Bytes;
 auto Path=FPaths::ProjectContentDir()/TEXT("PassengerData/PVG_Routes.bin");
 if(!FFileHelper::LoadFileToArray(Bytes,*Path)||Bytes.Num()<20+Floors.Num()*4)return false;
 auto FileHeader=reinterpret_cast<const uint32*>(Bytes.GetData());
 if(FMemory::Memcmp(Bytes.GetData(),"PVG2",4)||FileHeader[1]!=uint32(Floors.Num())||FileHeader[2]!=uint32(Spots.Num())||FileHeader[3]!=uint32(Doors.Num()))return false;
 FTCHARToUTF8 Utf(*Doc);
 if(FCrc::MemCrc32(Utf.Get(),Utf.Length())!=FileHeader[4]){
    UE_LOG(LogTemp,Warning,TEXT("PVG_ROUTE geometry data do not match"));
    return false;
 }
 static_assert(sizeof(FTriangle)==36,"route format requires packed int32");
 int32 HSize=20+Floors.Num()*4;
 int64 Count=0;
 for(int32 I=0;I<Floors.Num();++I)Count+=FileHeader[5+I];
 if(Count<1||Count>1500000||HSize+Count*36+Spots.Num()*4+Doors.Num()*8!=Bytes.Num())return false;
 G.Cells.SetNumUninitialized(int32(Count));
 FMemory::Memcpy(G.Cells.GetData(),Bytes.GetData()+HSize,Count*36);
 int32 Index=0;
 for(int32 K=0;K<Floors.Num();++K){
    auto& F=Floors[K];
    const int32 End=Index+int32(FileHeader[5+K]);
    for(;Index<End;++Index){
       const auto& C=G.Cells[Index];
       for(int32 Next:C.Next)if(Next<-1||Next>=Count)return false;
       int32 L=BinOf(FMath::Min3(C.XY[1],C.XY[3],C.XY[5])*.001);
       int32 H=BinOf(FMath::Max3(C.XY[1],C.XY[3],C.XY[5])*.001);
       if(H-L>1800)return false;
       for(int32 Row=L;Row<=H;++Row)F.Surface.FindOrAdd(Row).Add(Index);
    }
 }
 auto IDs=reinterpret_cast<const int32*>(Bytes.GetData()+HSize+Count*36);
 for(int32 I=0;I<Spots.Num();++I){
    if(!G.Cells.IsValidIndex(*IDs))return false;
    G.Dest.Add(*IDs++);
 }
 for(int32 I=0;I<Doors.Num();++I){
    int32 A=*IDs++,B=*IDs++;
    if(!G.Cells.IsValidIndex(A)||!G.Cells.IsValidIndex(B))return false;
    G.From.Add(A);G.To.Add(B);G.Links.Add(B,I);
 }
 G.Ready=true;
 UE_LOG(LogTemp,Display,TEXT("PVG_ROUTE cells=%d stops=%d portals=%d read=%.2fms"),G.Cells.Num(),G.Dest.Num(),G.From.Num(),(FPlatformTime::Seconds()-Begin)*1000.);
 return true;
}

int32 FWalk::Locate(int32 Floor,V2 P) const
{
 if(!Guide.Ready||!Floors.IsValidIndex(Floor))return INDEX_NONE;
 auto* Indices=Floors[Floor].Surface.Find(BinOf(P.Y));
 if(!Indices)return INDEX_NONE;
 for(int32 K:*Indices){
    const auto& C=Guide.Cells[K];
    const V2 A=C.At(0),B=C.At(1),D=C.At(2);
    if(P.X<FMath::Min3(A.X,B.X,D.X)-1.e-9||P.X>FMath::Max3(A.X,B.X,D.X)+1.e-9)continue;
    if(Cross2(B-A,P-A)<-1.e-9||Cross2(D-B,P-B)<-1.e-9||Cross2(A-D,P-D)<-1.e-9)continue;
    return K;
 }
 return INDEX_NONE;
}
bool FFloor::Clear(const V2& A,const V2& B)const
{
 // Both endpoints are in the admissible surface. A shortcut may not touch any hole or outer wall.
 if(V2::DistSquared(A,B)<1.e-9)return true;
 const V2 V=B-A;
 const int32 First=FMath::FloorToInt(FMath::Min(A.Y,B.Y)*.25),Last=FMath::FloorToInt(FMath::Max(A.Y,B.Y)*.25);
 const double Left=FMath::Min(A.X,B.X),Right=FMath::Max(A.X,B.X);
 for(int32 K=First;K<=Last;++K){
    const auto* Bin=Scan.Find(K);if(!Bin)continue;
    for(int32 Ref:*Bin){
       auto& E=Edges[Ref];
       if(K>First&&FMath::Min(E.A.Y,E.B.Y)<4.*K)continue;
       if(FMath::Min(E.A.X,E.B.X)>Right||FMath::Max(E.A.X,E.B.X)<Left)continue;
       auto W=E.B-E.A;
       const double Det=Cross2(V,W);
       if(FMath::Abs(Det)<1.e-13)continue;
       const auto U=E.A-A;
       double T=Cross2(U,W)/Det;
       if(T<=1.e-9||T>=1.-1.e-9)continue;
       double X=Cross2(U,V)/Det;
       if(X>=-1.e-9&&X<=1.+1.e-9)return false;
    }
 }
 return true;
}

void FWalk::GuideTo(int32 Index,bool Immediate)
{
 auto& G=Guide;G.Reset();
 if(Index<0)return;
 if(!G.Ready||!Spots.IsValidIndex(Index)){Toast=TEXT("步行引导数据不可用");ToastAge=3.f;return;}
 G.Target=Index;G.Pending=true;
 const auto& Destination=Spots[Index];
 const auto& Wing=Floors[Destination.Floor].Id;
 if(Wing.StartsWith(TEXT("S"))){
    if(Wing.EndsWith(TEXT("B")))G.SatelliteFlow=(Destination.Key.EndsWith(TEXT("Intl"))||Destination.Key.EndsWith(TEXT("IB")))?2:1;
    else if(Wing.EndsWith(TEXT("3"))||Destination.Key.Contains(TEXT("_G")))G.SatelliteFlow=2;
    else if(Wing.EndsWith(TEXT("2"))||Destination.Key.Contains(TEXT("_H")))G.SatelliteFlow=1;
 }
 if(Destination.Kind==TEXT("belt")){
    // Infer the baggage sector from the drawn reclaim zone. The independent
    // audit uses the published model numbering rather than these rectangles.
    G.ArrivalStation=Wing==TEXT("T11")?1:2;
    for(const auto& Zone:Floors[Destination.Floor].Zones){
       if(!Zone.Area.IsInsideOrOn(Destination.Pos))continue;
       if(Zone.Name==TEXT("国内行李提取"))G.ArrivalFlow=1;
       if(Zone.Name==TEXT("国际行李提取"))G.ArrivalFlow=2;
    }
 }else if(Destination.Kind==TEXT("arrival")&&Destination.Key.StartsWith(TEXT("T"))){
    G.ArrivalStation=Destination.Key.StartsWith(TEXT("T1"))?1:2;
    if(Destination.Name.Contains(TEXT("国际"))||Destination.Key==TEXT("T1bag0"))G.ArrivalFlow=2;
    if(Destination.Name.Contains(TEXT("国内"))||Destination.Key==TEXT("T1bag1"))G.ArrivalFlow=1;
 }
 const int32 N=G.Cells.Num();
 G.Tip.Init(INDEX_NONE,N);G.Cost.Init(1.e30,N);
 const int32 End=G.Dest[Index];
 G.Cost[End]=0.;G.Open.HeapPush(FRouteTask{End,0.});
 Invite=0.;ToastAge=0.;
 GuideStep(Immediate);
}
void FWalk::GuideStep(bool Immediate)
{
 auto& G=Guide;
 if(G.Target<0||Riding>=0||!Active)return;
 if(G.Pending){
    // Build a reverse distance field once per destination. Work in short time slices.
    const double Until=FPlatformTime::Seconds()+.0035;
    int32 Popped=0;
    const auto& GoalFloor=Floors[Spots[G.Target].Floor].Id;
    // The terminals and the two satellites form three connected precincts.
    // A shuttle leg must move toward the destination on this three-node tree.
    // All above-ground points in one precinct connect without a platform.
    auto OnSatellite=[&](const FString& Station){
       return GoalFloor.StartsWith(TEXT("S"))&&GoalFloor[1]==Station[1];
    };
    while(!G.Open.IsEmpty()){
       FRouteTask Q;G.Open.HeapPop(Q,EAllowShrinking::No);
       int32 A=Q.Index;
       if(Q.Value>G.Cost[A])continue;
       auto Relax=[&](int32 B,double Distance,int32 Next){
           double Best=Distance+Q.Value;
           if(Best>=G.Cost[B])return;
           G.Cost[B]=Best;G.Tip[B]=Next;
           G.Open.HeapPush(FRouteTask{B,Best});
       };
       const auto& Cell=G.Cells[A];V2 AC=Cell.Center();
       for(int32 I=0;I<3;++I){
           int32 B=Cell.Next[I];if(B<0||G.Cost[B]<=Q.Value)continue;
           V2 U=Cell.At(I),V=Cell.At((I+1)%3);
           const double Width=V2::Distance(U,V);
           // Penalise very narrow detours around seats. Crossing an edge through
           // its midpoint gives a physically valid cost even on a thin triangle.
           V2 Mid=(U+V)*.5;
           double D=V2::Distance(Mid,AC)+V2::Distance(Mid,G.Cells[B].Center());
           Relax(B,D+FMath::Max(0.,1.07-Width)*.337,A);
       }
       for(auto It=G.Links.CreateConstKeyIterator(A);It;++It){
           int32 Ref=It.Value();
           auto& D=Doors[Ref];
           int32 B=G.From[Ref];
           const FString& Src=Floors[D.From].Id;
           const FString& Dest=Floors[D.To].Id;
           const bool IsTrain=D.Kind==TEXT("train");
           if(IsTrain){
              if(Dest.StartsWith(TEXT("S"))!=OnSatellite(Dest))continue;
           }else if(Dest.EndsWith(TEXT("B"))&&GoalFloor!=Dest){
              // Only enter a platform to board or to reach a station landmark.
              // In particular a trip within T2 cannot use an S2 round trip.
              if(Dest.StartsWith(TEXT("S"))==OnSatellite(Dest))continue;
           }
           double Charge=IsTrain?259.:D.Kind==TEXT("lift")?32.4:D.Duration*1.63;
           // Give extra descents lower priority than any above-ground walk.
           // A station must never become a transfer lobby between two lifts.
           // Every legitimate journey pays the same charge once per boarding.
           if(!IsTrain&&Dest.EndsWith(TEXT("B")))Charge+=100000.;
           // A domestic shuttle plus a transfer may be metres shorter than
           // the international departure route. Prefer the correct sector,
           // and avoid sending departing passengers through an arrivals hall.
           // The bias affects selection only. Displayed walking distances use
           // actual segment lengths, and visitors can still freely explore.
           // For a matching reclaim hall, leave the train through Arrivals.
           // Choosing an unrelated terminal or exploring other floors stays possible.
           // Prefer the public escalators for shuttle boarding. Accessible
           // lifts remain operable at the doors and serve the arrival halls.
           if(D.Kind==TEXT("lift")&&(Src.EndsWith(TEXT("B"))||Dest.EndsWith(TEXT("B")))&&
              D.DepartureLink)Charge+=326.;
           if(Spots[G.Target].Key.StartsWith(TEXT("APM"))){
              if(!IsTrain&&(Src.EndsWith(TEXT("B"))||Dest.EndsWith(TEXT("B")))&&!D.Extra.StartsWith(TEXT("APM")))Charge+=1310.;
              if(IsTrain&&D.Flow!=(Spots[G.Target].Name.Contains(TEXT("国际"))?2:1))Charge+=4200.;
           }
           if(G.ArrivalFlow){
              const auto* Station=G.ArrivalStation==1?TEXT("T1B"):TEXT("T2B");
              if(IsTrain&&Dest==Station&&D.Flow!=G.ArrivalFlow)Charge+=12000.;
              if(!IsTrain&&Src==Station&&D.DepartureLink)Charge+=6000.;
           }
           if(G.SatelliteFlow){
              if(IsTrain&&Dest.StartsWith(TEXT("S"))&&D.Flow!=G.SatelliteFlow)Charge+=2250.;
              if(!IsTrain){
                  if(Dest.StartsWith(TEXT("T"))&&Dest.EndsWith(TEXT("B"))&&!D.DepartureLink)Charge+=860.;
                  if(Src.StartsWith(TEXT("S"))&&Src.EndsWith(TEXT("B"))&&
                     (!D.DepartureLink||D.Flow!=G.SatelliteFlow))Charge+=656.;
              }
           }
           Relax(B,Charge+V2::Distance(G.Cells[B].Center(),D.P)+V2::Distance(D.Q,AC),-2-Ref);
       }
       if(!Immediate&&((++Popped&1023)==0)&&FPlatformTime::Seconds()>Until)return;
    }
    G.Pending=false;
 }
 if(Here==G.Level&&!Immediate){
    // While following, the line is shortened by the same steps used to walk it.
    if(G.Following)return;
    if(Time-G.LastUpdate<.114||V2::DistSquared(G.Last,Pos)<.033)return;
 }
 G.Level=Here;G.Last=Pos;G.LastUpdate=Time;
 if(!Route(Here,Pos,G.Line,G.Leg)){
    Toast=TEXT("请移到过道中重新选点");ToastAge=2.46f;G.Reset();return;
 }
 G.Distance=0.;
 for(int32 K=1;K<G.Line.Num();++K)G.Distance+=V2::Distance(G.Line[K-1],G.Line[K]);
 if(!G.Following&&G.Leg<0&&G.Distance<1.687){
    Toast=TEXT("已到达    ")+Spots[G.Target].Name;ToastAge=4.1f;G.Reset();
 }
}
bool FWalk::Route(int32 Floor,V2 Point,TArray<V2>& Path,int32& Link) const
{
 const auto& G=Guide;Link=INDEX_NONE;Path.Reset();
 int32 T=Locate(Floor,Point);
 if(T<0||G.Target<0||G.Pending||G.Cost[T]>=1.e29)return false;
 const auto& F=Floors[Floor];
 TArray<V2> Raw;Raw.Reserve(128);Raw.Add(Point);
 while(T!=G.Dest[G.Target]){
    const int32 Next=G.Tip[T];
    if(Next==-1)return false;
    if(Next<-1){Link=-Next-2;Raw.Add(Doors[Link].P);break;}
    const auto& A=G.Cells[T];
    int32 Edge=0;
    for(;Edge<3;++Edge)if(A.Next[Edge]==Next)break;
    if(Edge==3||G.Cost[T]<=G.Cost[Next])return false;
    Raw.Add((A.At(Edge)+A.At((Edge+1)%3))*.5);
    T=Next;
 }
 if(Link<0)Raw.Add(Spots[G.Target].Pos);
 // Pull each straight corridor taut, keeping a little space off fixtures by
 // using the shared portal midpoints near bends. Never fit a curve through a wall.
 int32 I=0;Path.Reserve(32);Path.Add(Raw[0]);
 while(I+1<Raw.Num()){
    int32 Good=I+1,Bad=Raw.Num(),K=2;
    while(I+K<Raw.Num()){
       if(!F.Clear(Raw[I],Raw[I+K])){Bad=I+K;break;}
       Good=I+K;K*=2;
    }
    while(Good+1<Bad){
       int32 J=(Bad+Good)/2;
       if(F.Clear(Raw[I],Raw[J]))Good=J;else Bad=J;
    }
    // In concave court areas a later waypoint can be visible before a
    // closer one. The last few portals remove a needless loop at doorways.
    for(int32 J=FMath::Min(Good+7,Raw.Num()-1);J>Good+1;--J){
       if(F.Clear(Raw[I],Raw[J])){Good=J;break;}
    }
    if(Path.Num()>=2&&F.Clear(Path[Path.Num()-2],Raw[Good]))Path.Pop(EAllowShrinking::No);
    Path.Add(Raw[Good]);I=Good;
 }
 return true;
}
bool FWalk::ValidateRoutes()
{
 // Recreate routes as the player sees them, then move the collision body
 // through every straight section and across each selected transfer.
 if(!Guide.Ready||!Active||Spots.Num()<2)return false;
 int32 Failed=0,Ok=0,Legs=0,Parts=0;double Walked=0.;
 double Begin=FPlatformTime::Seconds();
 for(auto Id:{TEXT("Whale"),TEXT("S1heart"),TEXT("S2heart"),TEXT("T11A"),TEXT("T22A"),TEXT("TrainT2Intl"),TEXT("C77play"),TEXT("Museum"),TEXT("SitS2"),TEXT("CoachNorth"),TEXT("CoachSouth"),TEXT("Post1")}){
    int32 Goal=Spots.IndexOfByPredicate([Id](const FDestination& S){return S.Key==Id;});
    if(Goal==INDEX_NONE){++Failed;continue;}
    GuideTo(Goal,true);
    if(Guide.Target!=Goal){++Failed;continue;}
    for(auto& StartPoint:Spots){
       V2 P=StartPoint.Pos;int32 Floor=StartPoint.Floor;
       bool Arrived=false;int32 Attempts=0;
       while(Attempts++<38){
          TArray<V2> Path;int32 Link=-1;
          if(!Route(Floor,P,Path,Link))break;
          ++Legs;bool Good=true;
          for(int32 K=1;K<Path.Num();++K){
             ++Parts;Walked+=V2::Distance(P,Path[K]);
             if(!Floors[Floor].Clear(P,Path[K])){Good=false;break;}
             // Sample the complete polyline on a subset, and check the entire
             // population's segment endpoints and exact wall intersections.
             if((StartPoint.Shot%31)==0){
                Floors[Floor].Advance(P,Path[K]-P);
                if(!P.Equals(Path[K],.022)){Good=false;break;}
             }
             P=Path[K];
             if(!Floors[Floor].Contains(P)){Good=false;break;}
          }
          if(!Good)break;
          if(Link<0){Arrived=Floor==Spots[Goal].Floor&&P.Equals(Spots[Goal].Pos,.015);break;}
          const auto& D=Doors[Link];if(!P.Equals(D.P,.012)||D.From!=Floor)break;
          Floor=D.To;P=D.Q;
       }
       if(Arrived)++Ok;
       else if(++Failed<=30){
          UE_LOG(LogTemp,Error,TEXT("PVG_ROUTE_FAULT %s -> %s %s %.5f %.5f attempts=%d"),*StartPoint.Key,Id,*Floors[Floor].Id,P.X,P.Y,Attempts);
       }
    }
 }
 Guide.Reset();
 int Verified=0,CheckedEntries=0,WrongEntries=0;
 for(const auto& D:Spots){
    if(D.Kind!=TEXT("gate"))continue;
    int32 ID=ShotIndex.FindChecked(D.Shot);
    GuideTo(ID,true);
    if(!ValidateDeparture(ID))++Failed;
    else ++Verified;
    const bool West=D.Key.StartsWith(TEXT("S1_"))||D.Key.StartsWith(TEXT("T1_"));
    for(const auto& Entry:Spots){
       if(Entry.Kind!=TEXT("door")&&Entry.Kind!=TEXT("island"))continue;
       if(Floors[Entry.Floor].Id!=(West?TEXT("T13"):TEXT("T23")))continue;
       ++CheckedEntries;
       if(!ValidateDeparture(ID,false,&Entry))++WrongEntries;
    }
 }
 UE_LOG(LogTemp,Display,TEXT("PVG_DEPARTURE_CHECK gates=%d failed=%d"),Verified,Failed);
 UE_LOG(LogTemp,Display,TEXT("PVG_ENTRY_CHECK journeys=%d failed=%d"),CheckedEntries,WrongEntries);
 Failed+=WrongEntries;
 int32 Belts=0,Trips=0,BadTrips=0;
 for(const auto& D:Spots){
    if(D.Kind!=TEXT("belt"))continue;
    const int32 Goal=ShotIndex.FindChecked(D.Shot);
    GuideTo(Goal,true);++Belts;
    Trips+=CheckReclaim(Goal,BadTrips);
 }
 UE_LOG(LogTemp,Display,TEXT("PVG_RETURN_CHECK belts=%d journeys=%d failed=%d"),Belts,Trips,BadTrips);
 Failed+=BadTrips;
 Guide.Reset();
 UE_LOG(LogTemp,Display,TEXT("PVG_ROUTE_CHECK ok=%d failed=%d legs=%d parts=%d metres=%.0f seconds=%.3f"),Ok,Failed,Legs,Parts,Walked,FPlatformTime::Seconds()-Begin);
 return Failed==0;
}
}
