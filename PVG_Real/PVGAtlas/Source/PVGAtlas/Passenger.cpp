#include "Passenger.h"
#include "AtlasFly.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "GameFramework/PlayerController.h"
#include "Components/PointLightComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/AudioComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Serialization/JsonSerializer.h"
#include "Misc/Paths.h"
#include "Misc/FileHelper.h"

namespace Passenger
{
#if WITH_EDITOR
bool AuditPassengerTrips(const FWalk& Source);
#endif
using FArr=TArray<TSharedPtr<FJsonValue>>;
static FORCEINLINE V2 XY(const FArr& A,int32 I=0){return V2(A[I]->AsNumber(),A[I+1]->AsNumber());}
static FORCEINLINE FVector Site(V2 At,double H){return FVector(At.Y*100.,At.X*100.,H*100.);}
static FORCEINLINE int32 Strip(double Y){return FMath::FloorToInt(Y*.25);}
static void ReadEdges(const FArr& Rings,FFloor& F,bool Contour)
{
 auto& Out=Contour?F.Contour:F.Edges;
 for(auto& R:Rings){
  auto& L=R->AsArray();
  for(int32 K=0;K+1<L.Num();K+=2){
   V2 A=XY(L,K),B=XY(L,K+2>=L.Num()?0:K+2);
   if(A.Equals(B,.0002))continue;
   const int32 Idx=Out.Add({A,B});
   if(!Contour)for(int32 Bin=Strip(FMath::Min(A.Y,B.Y));Bin<=Strip(FMath::Max(A.Y,B.Y));++Bin)
       F.Scan.FindOrAdd(Bin).Add(Idx);
  }
 }
}
bool FFloor::Contains(const V2& P)const
{
 auto* Bucket=Scan.Find(Strip(P.Y));
 if(!Bucket||!Bounds.IsInsideOrOn(P))return false;
 bool Within=false;
 for(int32 Index:*Bucket){
    const auto& E=Edges[Index];
    const V2& A=E.A;
    const V2& B=E.B;
    if((A.Y>P.Y)!=(B.Y>P.Y)&&P.X<(B.X-A.X)*(P.Y-A.Y)/(B.Y-A.Y)+A.X)Within=!Within;
 }
 return Within;
}
bool FFloor::Advance(V2& P,V2 Delta)const
{
 const auto Original=P;
 const int32 Parts=FMath::Max(1,FMath::CeilToInt(Delta.Size()/.079));
 Delta/=Parts;
 for(int32 Step=0;Step<Parts;++Step){
    if(Contains(P+Delta)){P+=Delta;continue;}
    // Slide along the nearest boundary. Re-check every substep so a rail cannot be crossed.
    double Best=1.e10;
    V2 Tangent(0,0);
    auto* Bucket=Scan.Find(Strip(P.Y+Delta.Y));
    if(Bucket)for(int32 I:*Bucket){
       const FEdge& E=Edges[I];
       const auto AB=E.B-E.A;
       double Len=AB.SizeSquared();
       const auto Gap=P+Delta-E.A;
       double T=FMath::Clamp((AB|Gap)/FMath::Max(Len,1.e-12),0.,1.);
       double Dist=(Gap-T*AB).SizeSquared();
       if(Dist<Best){Tangent=AB;Best=Dist;}
    }
    const auto Slide=Tangent*((Delta|Tangent)/FMath::Max(Tangent.SizeSquared(),1.e-12));
    if(!Slide.IsNearlyZero(1.e-5)&&Contains(P+Slide))P+=Slide;
    else{
       V2 A(Delta.X,0.),B(0.,Delta.Y);
       if(FMath::Abs(A.X)<FMath::Abs(B.Y))Swap(A,B);
       if(Contains(P+A))P+=A;
       else if(Contains(P+B))P+=B;
    }
 }
 return !Original.Equals(P,1.e-5);
}
FString FFloor::Describe(const V2& P)const
{
 const FZone* Best=nullptr;
 for(const auto& Z0:Zones)if(Z0.Area.IsInsideOrOn(P)&&(!Best||Z0.Area.GetArea()<Best->Area.GetArea()))Best=&Z0;
 if(Best){FString A,B;Title.Split(TEXT(" · "),&A,&B);return (A.IsEmpty()?Title:A)+TEXT("  /  ")+Best->Name;}
 return Title;
}
bool FWalk::Enclosed(const FVector& World)const
{
 // Optional shell guard when the player disables fly-through in Settings.
 const V2 P(World.Y*.01,World.X*.01);
 const double Z=World.Z*.01;
 if(Z>46.||P.X<-340.||P.X>630.||P.Y<-950.||P.Y>2110.)return false;
 if(P.Y>1206.&&P.Y<1623.){
    if(P.X>352.32&&P.X<492.7&&Z<38.8)return true;
    if(P.X>-232.3&&P.X<-101.89&&P.Y>1211.6&&P.Y<1616.4&&Z<37.2)return true;
    if(P.X>106.&&P.X<154.&&P.Y>1297.&&P.Y<1525.&&Z<45.4)return true;
 }
 const double Roof=P.Y<40.?40.1:(P.X>344.?29.21:25.4);
 if(Z>=Roof)return false;
 for(const auto& F:Floors){
    if(F.Z<0.||!F.Bounds.ExpandBy(2.4).IsInsideOrOn(P))continue;
    bool Within=false;
    const double Margin=P.Y<40.?2.31:1.145;
    for(const auto& E:F.Contour){
       const V2& A=E.A;const V2& B=E.B;
       if(P.Y<FMath::Min(A.Y,B.Y)-Margin||P.Y>FMath::Max(A.Y,B.Y)+Margin)continue;
       if((A.Y>P.Y)!=(B.Y>P.Y)&&P.X<(B.X-A.X)*(P.Y-A.Y)/(B.Y-A.Y)+A.X)Within=!Within;
       const V2 U=B-A;
       const double T=FMath::Clamp(((P-A)|U)/FMath::Max(U.SizeSquared(),1.e-9),0.,1.);
       if(V2::DistSquared(P,A+T*U)<Margin*Margin)return true;
    }
    if(Within)return true;
 }
 return false;
}
bool FWalk::OutsideStep(const FVector& Last,FVector& Goal)const
{
 if(FMath::Min(Last.Z,Goal.Z)>4600.||Last.Equals(Goal,.0001))return false;
 FVector At=Last;
 const int32 Steps=FMath::Max(1,FMath::CeilToInt((Goal-Last).Size()/72.));
 const FVector Delta=(Goal-Last)/Steps;
 bool Stopped=false;
 for(int32 Step=0;Step<Steps;++Step){
    if(!Enclosed(At+Delta)){At+=Delta;continue;}
    Stopped=true;
    // Allow vertical and lateral escape when the target looks into a facade.
    for(int I=2;I>=0;--I){
       auto Axis=At;Axis[I]+=Delta[I];
       if(!Enclosed(Axis))At=Axis;
    }
 }
 if(Stopped)Goal=At;
 return Stopped;
}
bool FWalk::Read(AAtlasFly& Fly)
{
 const double Begin=FPlatformTime::Seconds();
 FString Text;
 const FString Path=FPaths::ProjectContentDir()/TEXT("PassengerData/PVG_Walk.json");
 if(!FFileHelper::LoadFileToString(Text,*Path)){UE_LOG(LogTemp,Warning,TEXT("PVG_WALK missing %s"),*Path);return false;}
 TSharedPtr<FJsonObject> Doc;
 if(!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text),Doc)||!Doc.IsValid()||Doc->GetIntegerField(TEXT("version"))!=2)return false;
 TMap<FString,int32> IDs;
 int32 Count=0,NumChairs=0,Rejected=0;
 for(auto& V:Doc->GetArrayField(TEXT("floors"))){
    const auto& J=V->AsObject();
    auto& F=Floors.AddDefaulted_GetRef();
    F.Id=J->GetStringField(TEXT("id"));F.City=J->GetStringField(TEXT("city"));F.Title=J->GetStringField(TEXT("title"));F.Z=J->GetNumberField(TEXT("z"));
    IDs.Add(F.Id,Floors.Num()-1);
    auto& A=J->GetArrayField(TEXT("bounds"));F.Bounds=FBox2D(XY(A),XY(A,2));
    ReadEdges(J->GetArrayField(TEXT("loops")),F,false);
    ReadEdges(J->GetArrayField(TEXT("outer")),F,true);
    Count+=F.Edges.Num();
    const TArray<TSharedPtr<FJsonValue>>* Seats=nullptr;
    if(J->TryGetArrayField(TEXT("seats"),Seats)){
        F.Chairs.Reserve(Seats->Num());
        for(const auto& Record:*Seats){
            const auto& A0=Record->AsArray();if(A0.Num()!=5){++Rejected;continue;}
            V2 Foot=XY(A0),Eye=XY(A0,2);
            const double DX=V2::Distance(Foot,Eye);
            double H0=A0[4]->AsNumber();
            if(DX<.45||DX>1.05||H0<1.||H0>1.37||!F.Contains(Foot)){++Rejected;continue;}
            int32 Index=F.Chairs.Add({Foot,Eye,H0});
            F.Rows.FindOrAdd(FFloor::SeatCell(Foot)).Add(Index);
            ++NumChairs;
        }
    }
    for(const auto& Z:J->GetArrayField(TEXT("zones"))){
        auto& Data=Z->AsArray();
        F.Zones.Add({Data[0]->AsString(),FBox2D(XY(Data,1),XY(Data,3))});
    }
 }
 UE_LOG(LogTemp,Display,TEXT("PVG_CHAIRS ready=%d rejected=%d"),NumChairs,Rejected);
 int32 Bad=Rejected;
 for(auto& V:Doc->GetArrayField(TEXT("spots"))){
    auto& J=V->AsObject();
    auto& S=Spots.AddDefaulted_GetRef();
    S.Key=J->GetStringField(TEXT("id"));S.Name=J->GetStringField(TEXT("title"));S.Kind=J->GetStringField(TEXT("type"));
    S.Floor=IDs.FindChecked(J->GetStringField(TEXT("level")));
    S.Shot=J->GetIntegerField(TEXT("shot"));S.Pos=XY(J->GetArrayField(TEXT("p")));
    S.Eye=J->GetNumberField(TEXT("h"));S.Yaw=J->GetNumberField(TEXT("yaw"));
    S.Pitch=J->GetNumberField(TEXT("pitch"));S.Fov=J->GetNumberField(TEXT("fov"));
    if(!Floors[S.Floor].Contains(S.Pos))++Bad;
    ShotIndex.Add(S.Shot,Spots.Num()-1);
 }
 for(auto& V:Doc->GetArrayField(TEXT("portals"))){
    auto& J=V->AsObject();
    auto& D=Doors.AddDefaulted_GetRef();
    D.From=IDs.FindChecked(J->GetStringField(TEXT("src")));D.To=IDs.FindChecked(J->GetStringField(TEXT("dst")));
    D.Name=J->GetStringField(TEXT("title"));D.Kind=J->GetStringField(TEXT("kind"));D.Extra=J->GetStringField(TEXT("extra"));
    D.P=XY(J->GetArrayField(TEXT("p")));D.Q=XY(J->GetArrayField(TEXT("q")));
    D.Yaw=J->GetNumberField(TEXT("enter"));D.Exit=J->GetNumberField(TEXT("exit"));
    D.Duration=J->GetNumberField(TEXT("duration"));D.Radius=J->GetNumberField(TEXT("r"));
    auto& Mid=J->GetArrayField(TEXT("mid"));
    if(Mid.Num()>=2){D.Lead=Mid[0]->AsNumber();D.Run=Mid[1]->AsNumber();}
    if(Mid.Num()>2)D.Bay=Mid[2]->AsNumber();
    if(!Floors[D.From].Contains(D.P)||!Floors[D.To].Contains(D.Q))++Bad;
    Floors[D.From].Doors.Add(Doors.Num()-1);
 }
 // Keep the service on the guidance panel consistent with the station
 // overhead signs. Both travel directions share the same platform partitions.
 for(auto& D:Doors){
    const bool ByTrain=D.Kind==TEXT("train");
    const bool Down=Floors[D.To].Id.EndsWith(TEXT("B"));
    if(!ByTrain&&!Down&&!Floors[D.From].Id.EndsWith(TEXT("B")))continue;
    if(ByTrain){
       D.Flow=D.Name.Contains(TEXT("国际"))?2:1;continue;
    }
    if(D.Extra==TEXT("APMD")||D.Extra==TEXT("APMI")){
       // The rising and descending combs differ by the lane width.
       D.Flow=D.Extra==TEXT("APMI")?2:1;D.DepartureLink=true;
       if(Down)D.Name.ReplaceInline(TEXT("捷运"),D.Flow==2?TEXT("国际捷运"):TEXT("国内捷运"));
       continue;
    }
    const auto* Opposite=Doors.FindByPredicate([&](const FPortal& R){
       return R.From==D.To&&R.To==D.From&&D.P.Equals(R.Q,.005)&&D.Q.Equals(R.P,.005);
    });
    if(!Opposite)continue;
    const FString& Lobby=Down?Opposite->Name:D.Name;
    D.DepartureLink=Lobby.Contains(TEXT("候机"));
    D.Flow=Lobby.Contains(TEXT("国际"))?2:Lobby.Contains(TEXT("国内"))?1:0;
    if(!D.Flow){
       const FString Sector=Down?Floors[D.To].Describe(D.Q):Floors[D.From].Describe(D.P);
       D.Flow=Sector.Contains(TEXT("国际"))?2:Sector.Contains(TEXT("国内"))?1:0;
    }
    if(Down&&D.Flow)D.Name.ReplaceInline(TEXT("捷运"),D.Flow==2?TEXT("国际捷运"):TEXT("国内捷运"));
 }
 for(auto& V:Doc->GetArrayField(TEXT("belts"))){
    auto& A=V->AsArray();
    int32 I=Tracks.Add({XY(A,1),XY(A,3),A[5]->AsNumber(),A[6]->AsNumber()});
    Floors[IDs.FindChecked(A[0]->AsString())].Tracks.Add(I);
 }
 for(auto& V:Doc->GetArrayField(TEXT("emitters"))){
    auto& A=V->AsArray();
    const int32 I=Lamps.Add({Site(XY(A,1),A[3]->AsNumber()),FLinearColor::FromSRGBColor(FColor::FromHex(A[6]->AsString())),A[4]->AsNumber(),A[5]->AsNumber()});
    Floors[IDs.FindChecked(A[0]->AsString())].Emitters.Add(I);
 }
 TMap<FString,UInstancedStaticMeshComponent*> Kinds;
 for(TActorIterator<AActor> It(Fly.GetWorld());It;++It){
    auto* C=It->FindComponentByClass<UInstancedStaticMeshComponent>();
    if(!C||!C->GetStaticMesh())continue;
    auto Name=C->GetStaticMesh()->GetName();
    if(Name.StartsWith(TEXT("Pace"))||Name.StartsWith(TEXT("TrackCase"))){
      FString Key,End;Name.Split(TEXT("_"),&Key,&End);
      C->SetMobility(EComponentMobility::Movable);
      if(Key.StartsWith(TEXT("Pace")))C->SetNumCustomDataFloats(2);
      Kinds.Add(Key,C);
    }
 }
 for(auto& V:Doc->GetArrayField(TEXT("motion"))){
    const auto& J=V->AsObject();
    const auto Name=J->GetStringField(TEXT("key"));
    auto* Mesh=Kinds.FindRef(Name);
    auto& M=Motion.AddDefaulted_GetRef();
    M.Floor=IDs.FindChecked(J->GetStringField(TEXT("level")));
    M.Key=Name;M.Kind=J->GetStringField(TEXT("kind"));M.Mesh=Mesh;
    M.Index=J->GetIntegerField(TEXT("idx"));M.Phase=J->GetNumberField(TEXT("t"));M.Speed=J->GetNumberField(TEXT("s"));
    M.A=XY(J->GetArrayField(TEXT("u")));M.B=XY(J->GetArrayField(TEXT("v")));
    if(!Mesh||M.Index>=Mesh->GetInstanceCount()){++Bad;continue;}
    FTransform T;Mesh->GetInstanceTransform(M.Index,T,true);M.Alt=T.GetTranslation().Z*.01;M.Scale=T.GetScale3D();
    const FArr* Points=nullptr;
    if(J->TryGetArrayField(TEXT("path"),Points)&&Points){
        for(const auto& Pair:*Points){
            auto P=XY(Pair->AsArray());
            M.Lengths.Add(M.Path.IsEmpty()?0.:M.Lengths.Last()+V2::Distance(M.Path.Last(),P));
            M.Path.Add(P);
        }
    }
 }
 UE_LOG(LogTemp,Display,TEXT("PVG_WALK floors=%d spots=%d links=%d edges=%d lights=%d actors=%d types=%d faults=%d loaded=%.3fs"),Floors.Num(),Spots.Num(),Doors.Num(),Count,Lamps.Num(),Motion.Num(),Kinds.Num(),Bad,FPlatformTime::Seconds()-Begin);
 GroundMesh.Load();
 Air.Load(Fly,*this);
 PrepareDirectory();
 Shuttle.Attach(Fly,*this);
 if(!ReadRoutes(Text))UE_LOG(LogTemp,Warning,TEXT("PVG_ROUTE unavailable"));
#if WITH_EDITOR
 if(FParse::Param(FCommandLine::Get(),TEXT("AtlasCheckAllPairs"))){
    if(!AuditPassengerTrips(*this))UE_LOG(LogTemp,Error,TEXT("PVG_MATRIX unsuccessful"));
    FPlatformMisc::RequestExit(false);
 }
#endif
 return ShotIndex.Contains(100);
}
bool FWalk::Enter(AAtlasFly& Fly,int32 Shot)
{
 const int32* I=ShotIndex.Find(Shot);
 if(!I)return false;
 Air.Clear();
 Shuttle.Reset();
 Current=*I;const auto& D=Spots[*I];
 const bool Prior=Indoors();
 if(Prior&&(Here!=D.Floor||V2::Distance(Pos,D.Pos)>90.)){StopNotice();UntilPA=FMath::Clamp(UntilPA,6.3,32.5);}
 Here=D.Floor;Pos=D.Pos;
 Guide.Reset();
 Start=Pos;Active=true;Height=D.Eye;Fly.FlightNearby=false;FlyFloor=INDEX_NONE;
 Airborne=false;JumpTime=JumpHeight=0.;Help=false;ToastAge=0.;Body=FGroundBody();
 Raised=LastFoot=0.;OnBelt=false;Picked=INDEX_NONE;FootHeight=Height;
 Menu=Fly.bCapture&&FParse::Param(FCommandLine::Get(),TEXT("AtlasDirectory"));
 Map=Fly.bCapture&&FParse::Param(FCommandLine::Get(),TEXT("AtlasMap"));
 MapFocus=Pos;Riding=INDEX_NONE;Nearby=INDEX_NONE;
 Seat=Chair=INDEX_NONE;Rest=0.;Standing=false;
 Drift=V2::ZeroVector;Travel=Raised=Stride=Speed=0.;Fade=0.;
 Fly.Shot=Shot;Fly.Yaw=D.Yaw;Fly.Pitch=D.Pitch;Fly.Place=D.Name;Fly.LabelTime=3.1f;
 Fly.bMap=Fly.bDirectory=Fly.bAutoTour=false;
 Fly.Motion=FVector::ZeroVector;
 Header=Floors[Here].Describe(Pos);
 Fly.SetActorLocationAndRotation(Site(Pos,Floors[Here].Z+D.Eye),FRotator(D.Pitch,D.Yaw,0.),false,nullptr,ETeleportType::TeleportPhysics);
 Fly.Lens=D.Fov;Fly.Optics->SetFieldOfView(Fly.Prefs.BaseFov(D.Fov));
 if(auto* C=Cast<APlayerController>(Fly.GetController()))if(C->PlayerCameraManager)C->PlayerCameraManager->SetGameCameraCutThisFrame();
 if(!Prior){Invite=12.;if(Mixer.IsValid())Mixer->SetVolumeMultiplier(1.f);}
 if(Fly.bCapture){
    FString Target;
    if(FParse::Value(FCommandLine::Get(),TEXT("AtlasGuide="),Target)){
       int32 Ref=Spots.IndexOfByPredicate([&](const FDestination& S){return S.Key==Target;});
       GuideTo(Ref,true);
    }
    if(FParse::Param(FCommandLine::Get(),TEXT("AtlasRouteTest")))ValidateRoutes();
 }
 Lights(Fly,.04f,true);
 UE_LOG(LogTemp,Display,TEXT("PVG_ENTER %d %s %s p=%.2f %.2f z=%.3f"),Shot,*Floors[Here].Id,*D.Key,Pos.X,Pos.Y,Floors[Here].Z+D.Eye);
 return true;
}
void FWalk::Leave(AAtlasFly& Fly)
{
 Air.Clear();
 Shuttle.Reset();
 if(Riding>=0){
    const auto& Link=Doors[Riding];
    const bool Arrived=Travel>Link.Duration*.5;
    ReturnFloor=Arrived?Link.To:Link.From;ReturnPos=Arrived?Link.Q:Link.P;
 }else if(Floors.IsValidIndex(Here)&&Floors[Here].Contains(Pos)){
    ReturnFloor=Here;ReturnPos=Pos;
 }
 Guide.Reset();Help=false;Finding=false;Seat=Chair=INDEX_NONE;
 Airborne=false;JumpTime=JumpHeight=0.;FlyFloor=INDEX_NONE;
 Fade=0.;Active=false;Body=FGroundBody();Menu=false;Map=false;Riding=INDEX_NONE;
 for(auto& L:Pool)if(L.Lamp.IsValid()){L.Lamp->SetVisibility(false);L.Ref=INDEX_NONE;L.Gain=0.f;}
 if(Mixer.IsValid())Mixer->SetVolumeMultiplier(0.f);
 for(auto& Clip:Sounds){Clip.Value.Running=false;Clip.Value.Gain=Clip.Value.Fade=0.;}
 InTrain=false;
}
void FWalk::RenderFilm(AAtlasFly& Fly,double U)
{
 if(!Spots.IsValidIndex(Current))return;
 const auto& P=Spots[Current];double T=U*U*(3.-2.*U);
 // Optional offline views use the actual ride/seat transforms and dynamic
 // lights. The user-facing gates, movement and boarding rules remain unchanged.
 if(FParse::Param(FCommandLine::Get(),TEXT("AtlasRide"))){
    const bool ByRail=P.Kind==TEXT("train");
    if(ByRail||P.Shot==115||P.Shot==116){
       if(Riding<0){
           int32 Ref=INDEX_NONE;double Nearest=1.e6;
           for(int32 I:Floors[P.Floor].Doors){
               const auto& D=Doors[I];
               if(D.Kind!=(ByRail?TEXT("train"):TEXT("stairs")))continue;
               // The public marker is next to the bulkhead. For the aisle shot,
               // select an open door near the other end of this same compartment.
               V2 Approach=P.Pos;
               if(P.Key==TEXT("TrainT2Intl"))Approach.Y+=16.73;
               double Gap=V2::DistSquared(Approach,D.P);
               if(Gap<Nearest){Nearest=Gap;Ref=I;}
           }
           if(Ref>=0){
              Pos=Doors[Ref].P;Board(Fly,Ref);
              UE_LOG(LogTemp,Display,TEXT("PVG_FILM_RIDE %d %s"),P.Shot,*Doors[Ref].Kind);
           }
       }
       if(Riding>=0){
          const auto& D=Doors[Riding];
          Travel=D.Duration*(ByRail?.218+.48*U:.231+.558*U);
          TurnOffset=ByRail?D.Run*(28.-T*32.):(T-.5)*14.;
          GlidePitch=ByRail?-2.6:D.To>=0&&Floors[D.To].Z<Floors[D.From].Z?-7.4:6.76;
          TravelStep(Fly,0.);return;
       }
    }else if(P.Kind==TEXT("rest")){
       if(Seat<0){CheckSeat(Fly);Seat=Chair;}
       if(Seat>=0){
           const auto& S=Floors[Here].Chairs[Seat];
           V2 V=S.Approach-S.Eye;
           double Y=FMath::RadiansToDegrees(FMath::Atan2(V.X,V.Y));
           Fly.SetActorLocationAndRotation(Site(S.Eye,Floors[Here].Z+S.Height),FRotator(-1.87,Y-10.+20.*T,0.));
           return;
       }
    }
 }
 double R=FMath::DegreesToRadians(P.Yaw);
 Pos=P.Pos;
 Floors[Here].Advance(Pos,V2(FMath::Sin(R),FMath::Cos(R))*2.64*T);
 Fly.SetActorLocationAndRotation(Site(Pos,Floors[Here].Z+P.Eye),FRotator(P.Pitch+.73*FMath::Sin(T*PI),P.Yaw+(T-.52)*(P.Shot%2?-13.:13.),0.));
}

void FWalk::Lights(AAtlasFly& Fly,float Dt,bool Reset)
{
 if(!Indoors()&&FlyFloor<0&&Pool.IsEmpty())return;
 const int32 Budget=Fly.Performance?9:17;
 if(Pool.Num()<Budget){
    for(int32 i=Pool.Num();i<Budget;++i){
        auto* C=NewObject<UPointLightComponent>(&Fly);
        C->SetMobility(EComponentMobility::Movable);
        C->SetCastShadows(false);
        C->SetIntensityUnits(ELightUnits::Candelas);
        C->SetIntensity(0.f);
        C->SetVisibility(false);
        C->SetSourceRadius(29.f);
        C->SetSoftSourceRadius(25.f);
        C->SetSpecularScale(.41f);
        Fly.AddInstanceComponent(C);C->RegisterComponent();
        Pool.AddDefaulted_GetRef().Lamp=C;
    }
 }
 const FVector Eye=Fly.GetActorLocation();
 TArray<TPair<double,int32>,TInlineAllocator<64>> Nearest;
 auto Add=[&](int32 Floor){
    for(int32 Ref:Floors[Floor].Emitters){
       const auto& L=Lamps[Ref];
       double Range=L.Radius*100.;
       double D=(Eye-L.Pos).SizeSquared()/(Range*Range);
       if(D<6.25)Nearest.Emplace(D,Ref);
    }
 };
 if(Indoors())Add(Here);else if(Floors.IsValidIndex(FlyFloor))Add(FlyFloor);
 if(Air.Paths.IsValidIndex(Air.Shown)){
    for(int32 Ref:Air.Paths[Air.Shown].Emitters){
       const auto& Lamp=Lamps[Ref];
       double D=(Eye-Lamp.Pos).SizeSquared()/FMath::Square(Lamp.Radius*100.);
       if(D<6.25)Nearest.Emplace(D,Ref);
    }
 }
 if(Riding>=0){
    if(Doors[Riding].To!=Here)Add(Doors[Riding].To);
    if(Doors[Riding].From!=Here)Add(Doors[Riding].From);
 }
 Nearest.Sort([](const auto& A,const auto& B){return A.Key<B.Key;});
 const int32 N=FMath::Min(Nearest.Num(),Budget);
 for(auto& Slot:Pool){
    if(Slot.Ref<0)continue;
    bool Keep=false;
    for(int32 i=0;i<N;++i)if(Nearest[i].Value==Slot.Ref){Keep=true;break;}
    if(!Keep){
        Slot.Gain=Reset?0.f:FMath::Max(0.f,Slot.Gain-Dt*3.33f);
        if(Slot.Gain<.002f){
            if(Slot.Lamp.IsValid())Slot.Lamp->SetVisibility(false);
            Slot.Ref=INDEX_NONE;
        }
    }
 }
 for(int32 i=0;i<N;++i){
   const int32 Ref=Nearest[i].Value;
   FLightSlot* Free=nullptr;
   for(auto& Slot:Pool){
     if(Slot.Ref==Ref){Free=&Slot;break;}
     if(Slot.Ref==INDEX_NONE&&!Free)Free=&Slot;
   }
   if(!Free||!Free->Lamp.IsValid())continue;
   const auto& L=Lamps[Ref];
   if(Free->Ref!=Ref){
      auto* C=Free->Lamp.Get();
      C->SetWorldLocation(L.Pos);
      C->SetLightColor(L.Color);
      C->SetAttenuationRadius(L.Radius*100.f);
      C->SetVisibility(true);
      Free->Ref=Ref;Free->Gain=0.f;
   }
   Free->Gain=Reset?1.f:FMath::Min(1.f,Free->Gain+Dt*4.46f);
 }
 for(auto& S:Pool)if(S.Ref!=INDEX_NONE&&S.Lamp.IsValid()){
   const auto& L=Lamps[S.Ref];
   S.Lamp->SetIntensity(float(L.Power*14.2*Fly.LampFactor*S.Gain));
 }
}
void FWalk::UpdateScene(AAtlasFly& Fly,float Dt,bool Reset)
{
 if(!Fly.Prefs.Open&&!Fly.IsNavigating())Shuttle.StepFlights(Fly.GetActorLocation(),Dt*(Shuttle.Fast?4.:1.),Riding);
 if(!Indoors()){
    if(Air.Paths.IsValidIndex(Air.Shown)){
       const auto& D=Air.Paths[Air.Shown];
       FVector Eye=Fly.GetActorLocation()*.01;
       auto Hit=D.Project(V2(Eye.Y,Eye.X));
       if(Hit.Error>5.8||FMath::Abs(Eye.Z-Hit.Z)>6.3)Air.Clear();
       else Lights(Fly,Dt,false);
    }
    const int32 Before=FlyFloor;
    FlyFloor=(Active||Fly.Prefs.V[AtlasPrefs::ClipFree])?FindLevel(Fly.GetActorLocation(),false):INDEX_NONE;
    Fly.FlightNearby=FlyFloor>=0&&(!Active||Body.Z<18.);
    if(Active&&!Fly.bCapture&&!Fly.SelfTest)PlaySounds(Fly,Dt);
    if(FlyFloor<0&&Before<0)return;
    Lights(Fly,Dt,Before!=FlyFloor);
    if(FlyFloor>=0&&!Fly.Prefs.Open){Time+=Dt;Passengers(Fly,Dt,Before!=FlyFloor);}
    return;
 }
 if(!Fly.Prefs.Open)Time+=Dt;
 Lights(Fly,Dt,Reset);
 if(!Fly.bCapture&&!Fly.SelfTest)PlaySounds(Fly,Dt);
 if(Fly.Prefs.Open)return;
 Passengers(Fly,Dt,Reset||Here!=LastFloor);
 if(Air.Open()){if(!Fly.IsNavigating())Air.StepGuests(Pos,Dt);LastFloor=Here;return;}
 Air.Detect(*this);
 if(Riding<0&&Seat<0&&!Airborne){NearbyPortal(Fly);CheckSeat(Fly);}
 if(Guide.Target>=0&&Riding<0)GuideStep();
 LastFloor=Here;
}
}

