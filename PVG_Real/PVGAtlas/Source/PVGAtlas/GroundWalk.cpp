#include "Passenger.h"
#include "AtlasFly.h"
#include "Camera/CameraComponent.h"
#include "Components/AudioComponent.h"

namespace Passenger
{
static FVector GroundEye(V2 P,double Z){return FVector(P.Y,P.X,Z)*100.;}

void FWalk::StartOutside(AAtlasFly& Fly,double Z)
{
 Active=true;Here=Current=Riding=Nearby=Seat=Chair=Picked=INDEX_NONE;
 Airborne=Standing=OnBelt=InTrain=Menu=Map=Help=Finding=false;
 JumpTime=JumpHeight=Travel=Fade=Rest=Raised=Stride=LastFoot=Speed=0.;
 Height=FootHeight=FGroundMesh::EyeHeight;
 Invite=ToastAge=0.;Guide.Reset();StopNotice();
 LaunchBelt=Drift=V2::ZeroVector;
 Body=FGroundBody();Body.Z=Body.LaunchZ=Z;Body.SetHome=true;
 Fly.bAutoTour=Fly.bMap=Fly.bDirectory=Fly.FlightNearby=false;
 Fly.Motion=FVector::ZeroVector;Fly.Lens=84.f;Fly.Shot=0;
 if(Mixer.IsValid())Mixer->SetVolumeMultiplier(1.f);
}

void FWalk::Land(AAtlasFly& Fly)
{
 if(LandOnBoard(Fly))return;
 Air.Clear();
 if(!GroundMesh.Ready()){
    Fly.Place=TEXT("缺少场地数据，请完整解压");Fly.LabelTime=6.f;return;
 }
 const FVector Eye=Fly.GetActorLocation()*.01;
 // Flight inertia ends here. Neither XY nor the heading is ever replaced by
 // a POI, a nearby building or the place where an earlier walk ended.
 Pos=V2(Eye.Y,Eye.X);
 StartOutside(Fly,Eye.Z-FGroundMesh::EyeHeight);
 const double Top=Eye.Z+.025;
 GroundMesh.Gather(Pos,.32,-20.,FMath::Max(Top+.1,2.),Body.Faces);
 FSupport Below=FGroundMesh::Below(Body.Faces,Pos,Top);
 if(!Below.Valid()){
    // Noclip can finish below the landscape. Recover vertically at this
    // coordinate, preserving underground platforms and roads when present.
    Below=FGroundMesh::Below(Body.Faces,Pos,.55);
 }
 if(Below.Valid()&&Body.Z<=Below.Z+.035){
    GroundContact(Fly,Below,false);
 }else{
    Airborne=true;
    Header=TEXT("原地下落");
 }
 GroundView(Fly);
 Lights(Fly,.04f,true);
}

void FWalk::ResetOutside(AAtlasFly& Fly)
{
 if(Body.SetHome)return;
 const FVector Eye=GroundEye(Start,Body.HomeZ+FGroundMesh::EyeHeight);
 Fly.Yaw=Body.HomeYaw;Fly.Pitch=Body.HomePitch;
 Fly.SetActorLocationAndRotation(Eye,FRotator(Fly.Pitch,Fly.Yaw,0.),false,nullptr,ETeleportType::TeleportPhysics);
 Land(Fly);
}

bool FWalk::ReachFloor(AAtlasFly& Fly)
{
 // Bind the passenger guide only after touching the slab at its own level.
 // A roof above a hall and the road above a station are distinct contacts.
 for(int32 I=0;I<Floors.Num();++I){
    const auto& F=Floors[I];
    if(FMath::Abs(F.Z-Body.Z)>.036||!F.Contains(Pos)||(Guide.Ready&&Locate(I,Pos)<0))continue;
    double Dist=1.e15;
    int32 Best=INDEX_NONE;
    for(int32 K=0;K<Spots.Num();++K){
       const auto& D=Spots[K];
       if(D.Floor!=I||D.Kind==TEXT("view"))continue;
       const double Value=V2::DistSquared(Pos,D.Pos);
       if(Value<Dist){Best=K;Dist=Value;}
    }
    if(Best<0)continue;
    Here=I;Current=Best;Start=Pos;
    Fly.Shot=Spots[Best].Shot;Fly.Lens=Spots[Best].Fov;
    Fly.FlightNearby=false;FlyFloor=INDEX_NONE;
    Fly.Place=Header=F.Describe(Pos);Body.Z=F.Z;
    Height=FootHeight=FGroundMesh::EyeHeight;Body.ViewOffset=0.;
    MapFocus=Pos;LastFloor=INDEX_NONE;
    Invite=4.5;Toast=TEXT("已进入旅客区    /    M 本层地图");ToastAge=2.f;
    UntilPA=FMath::Max(6.3,UntilPA);
    return true;
 }
 return false;
}

bool FWalk::ExitAtDoor(AAtlasFly& Fly,V2 Delta)
{
 if(!GroundMesh.Ready()||Pos.Y<1220.||Pos.Y>1610.||Riding>=0||Seat>=0)return false;
 const auto& F=Floors[Here];
 // The indoor masks stop 0.72 m before the slab edge. Cross only the open
 // centres of the 24 sliding departure doors, never the rest of the glazing.
 const bool West=F.Id==TEXT("T13");
 if(!West&&F.Id!=TEXT("T23"))return false;
 const auto End=Pos+Delta;
 if(West?(Delta.X<=0.||End.X< -97.04):(Delta.X>=0.||End.X>347.55))return false;
 if(F.Contains(End))return false;
 for(const auto& D:Spots){
    if(D.Floor!=Here||D.Kind!=TEXT("door")||FMath::Abs(Pos.X-D.Pos.X)>2.65||
       FMath::Abs(Pos.Y-D.Pos.Y)>1.78||FMath::Abs(End.Y-D.Pos.Y)>1.78)continue;
    const auto Pace=Drift;
    const double Up=Airborne?3.82-9.81*JumpTime:0.;
    const double Rise=JumpHeight;
    const bool InAir=Airborne;
    StartOutside(Fly,F.Z+Rise);
    Drift=Pace;Body.Kind=EGround::Road;
    Body.LaunchZ=F.Z;Body.Velocity=Up;Body.Jumping=Airborne=InAir;
    FlyFloor=INDEX_NONE;Lights(Fly,.04f,true);
    return true;
 }
 return false;
}

void FWalk::GroundContact(AAtlasFly& Fly,FSupport Support,bool Touchdown)
{
 const bool NewStart=Body.SetHome;
 Body.Z=Support.Z;Body.Kind=Support.Kind;
 Body.Velocity=JumpTime=JumpHeight=0.;
 Body.FastDrop=Body.Jumping=Airborne=false;
 if(Touchdown){
    LastFoot=Stride;++FootNo;
    Sample(Support.Kind==EGround::Grass||Support.Kind==EGround::Soil?TEXT("step_rubber"):TEXT("step_stone"),.354f);
 }
 if(NewStart){
    Start=Pos;Body.HomeZ=Body.Z;Body.HomePitch=Fly.Pitch;Body.HomeYaw=Fly.Yaw;
    Body.SetHome=false;
    Toast=TEXT("已落地    /    WASD 行走    空格跳跃    V 起飞");
    ToastAge=3.1f;
 }
 if(Support.Kind==EGround::Deck||Support.Kind==EGround::Road||Support.Kind==EGround::Transit){
    if(ReachFloor(Fly))return;
 }
}

void FWalk::GroundTick(AAtlasFly& Fly,V2 Delta,double Dt)
{
 const double Before=Body.Z;
 // Q fast-forwards only the vertical part of a long fall. The entire swept
 // interval is tested, even on the last frame of a high-speed descent.
 const double T=Body.FastDrop&&Before>5.?Dt*12.:Dt;
 const double V0=Body.Velocity,V1=FMath::Max(-62.,V0-9.81*T);
 const double Free=Before+(V0+V1)*(.5*T);
 GroundMesh.Gather(Pos,FGroundMesh::Radius+.09,FMath::Min(Free,Before)-.42,
                   FMath::Max(Before,Free)+FGroundMesh::Head+.4,Body.Faces);
 V2 Goal=FGroundMesh::Move(Body.Faces,Pos,Delta,Before,Airborne);
 Goal.X=FMath::Clamp(Goal.X,-6850.,6850.);
 Goal.Y=FMath::Clamp(Goal.Y,-7150.,6850.);
 if(!Airborne){
    const auto S=FGroundMesh::Below(Body.Faces,Goal,Before+FGroundMesh::Step);
    if(S.Valid()&&S.Z>=Before-FGroundMesh::Step){
       // A small step is legal only if there is still space for the head.
       if(S.Z>Before+.003&&FGroundMesh::Ceiling(Body.Faces,Goal,Before+FGroundMesh::Head-.01)<S.Z+FGroundMesh::Head)return;
       Pos=Goal;
       const double Change=S.Z-Before;
       if(FMath::Abs(Change)>.045)Body.ViewOffset=FMath::Clamp(Body.ViewOffset-Change,-.28,.28);
       // A single continuous kerb tile can straddle the passenger boundary.
       // Recheck after moving along it even when its material did not change.
       if(S.Kind!=Body.Kind||Body.SetHome||S.Kind==EGround::Deck||
          ((S.Kind==EGround::Road||S.Kind==EGround::Transit)&&Goal.Y>650.&&Goal.Y<2150.&&Goal.X> -340.&&Goal.X<630.))
          GroundContact(Fly,S,false);
       else Body.Z=S.Z;
       return;
    }
    // There is no nearby footing at the new XY. Keep horizontal velocity and
    // fall off the edge, without snapping directly to a lower level.
    Airborne=true;Body.Jumping=false;Body.LaunchZ=Before;
 }
 Pos=Goal;Body.Velocity=V1;Body.Z=Free;
 if(V0>0.){
    const double Top=FGroundMesh::Ceiling(Body.Faces,Pos,Before+FGroundMesh::Head-.012);
    if(Body.Z+FGroundMesh::Head>=Top){
       Body.Z=FMath::Max(Before,Top-FGroundMesh::Head-.002);Body.Velocity=0.;
    }
 }else{
    const FSupport S=FGroundMesh::Below(Body.Faces,Pos,Before+.012);
    if(S.Valid()&&Body.Z<=S.Z){
       GroundContact(Fly,S,true);
       return;
    }
 }
 JumpTime+=T;
 JumpHeight=Body.Jumping?FMath::Max(0.,Body.Z-Body.LaunchZ):0.;
 if(Body.Z< -16.){
    // A clipped underground mesh can end without a rendered floor below it.
    GroundMesh.Gather(Pos,.32,-15.,1.,Body.Faces);
    const auto Base=FGroundMesh::Below(Body.Faces,Pos,.55);
    if(Base.Valid())GroundContact(Fly,Base,true);
 }
}

void FWalk::GroundStep(AAtlasFly& Fly,V2 Request,float Dt,bool Sprint)
{
 const V2 Old=Pos;
 const bool FlyingDown=Airborne;
 const double Rate=Airborne?4.9:Request.IsNearlyZero()?18.746:12.;
 const int32 Steps=FMath::Max(1,FMath::CeilToInt(double(Dt)*FMath::Max(90.,FMath::Max(Request.Size(),Drift.Size())/.064)));
 const double T=double(Dt)/Steps;
 for(int32 I=0;I<Steps&&Outside();++I){
    Drift+=(Request-Drift)*FMath::Min(1.,Rate*T);
    if(Drift.IsNearlyZero(.0001))Drift=V2::ZeroVector;
    Body.ViewOffset*=FMath::Exp(-T*16.);
    if(!Airborne&&!Body.SetHome&&Drift.IsZero())continue;
    GroundTick(Fly,Drift*T,T);
 }
 const double Net=(Pos-Old).Size();
 Speed=Net/FMath::Max(.002f,Dt);
 double Gain=0.;
 if(!Airborne&&!FlyingDown){
    Stride+=Net/FMath::Max(Sprint?1.031:.739,Speed/(Sprint?3.76:2.94));
    if(Stride-LastFoot>=1.){
       LastFoot=Stride;++FootNo;
       const bool Soft=Body.Kind==EGround::Grass||Body.Kind==EGround::Soil;
       Sample(Soft?TEXT("step_rubber"):TEXT("step_stone"),Sprint?.296f:.184f);
    }
    if(Fly.Prefs.V[AtlasPrefs::Bob])Gain=FMath::Clamp(FMath::Min(Speed,Request.Size()+.1)/1.542,0.,1.);
 }
 GroundView(Fly,Gain,Sprint);
}

void FWalk::GroundView(AAtlasFly& Fly,double Gain,bool Sprint)
{
 if(Outside()){
    const auto* Name=FGroundMesh::Label(Body.Kind,Body.Z);
    if(Airborne&&!Body.Jumping)Header=FString::Printf(TEXT("%s    %.1f m"),Body.FastDrop?TEXT("快速下落"):TEXT("下落中"),Body.Z);
    else Header=Name;
    Fly.Place=Header;
 }
 const double Bob=FMath::Sin(Stride*2.*PI)*(.017+(Sprint?.01:0.))*Gain;
 FootHeight=Height+Body.ViewOffset+Bob;
 Fly.SetActorLocationAndRotation(GroundEye(Pos,Body.Z+FootHeight),FRotator(Fly.Pitch,Fly.Yaw,FMath::Sin(Stride*PI)*Gain*.116));
}
}
