#include "WalkMetro.h"
#include "Passenger.h"
#include "AtlasFly.h"
#include "EngineUtils.h"
#include "Engine/StaticMesh.h"
#include "Components/StaticMeshComponent.h"
#include "Components/PointLightComponent.h"

namespace Passenger
{
namespace ShuttleMath
{
static double Ramp(double T)
{
 T=FMath::Clamp(T,0.,1.);return T*T*(3.-2.*T);
}
// Integrate a smooth acceleration, coast and brake profile. Both ends are at rest.
static double Position(double T,double& Motor)
{
 constexpr double A=.19;
 T=FMath::Clamp(T,0.,1.);
 const double U=FMath::Min(T,1.-T);
 if(U<A){
    const double X=U/A;
    Motor=Ramp(X);
    const double S=A*X*X*X*(1.-.5*X)/(1.-A);
    return T<.5?S:1.-S;
 }
 Motor=1.;
 return (T-.5*A)/(1.-A);
}
}
void FShuttle::Attach(AAtlasFly& Fly,const FWalk& Walk)
{
 for(TActorIterator<AActor> It(Fly.GetWorld());It;++It){
    auto* Mesh=It->FindComponentByClass<UStaticMeshComponent>();
    if(!Mesh||!Mesh->GetStaticMesh())continue;
    FString Group,Level;
    for(const FName& Tag:It->Tags){
       FString Name=Tag.ToString();
       if(Name.RemoveFromStart(TEXT("PVGMetro_"))&&Name.Split(TEXT("_"),&Level,&Group))break;
    }
    if(Group.IsEmpty()){
       // Also allow hand-assembled maps with the original mesh paths.
       const FString Path=Mesh->GetStaticMesh()->GetPathName();
       if(!Path.Contains(TEXT("/Inside/"))||!Path.Contains(TEXT("/APM")))continue;
       Group=Mesh->GetStaticMesh()->GetName();
       int32 Prefix=Path.Find(TEXT("/Inside/"))+8;
       Level=Path.Mid(Prefix,3);
       int32 Split=0;
       if(Group.FindChar(TEXT('_'),Split))Group.LeftInline(Split);
    }
    const int32 Station=Walk.Floors.IndexOfByPredicate([&](const FFloor& F){return F.Id==Level;});
    if(Station<0)continue;
    if(Mesh->Mobility!=EComponentMobility::Movable)Mesh->SetMobility(EComponentMobility::Movable);
    if(Group.StartsWith(TEXT("APMStep"))){
        const bool Up=Group.EndsWith(TEXT("U"));
        const FString Label=TEXT("APM")+Group.Mid(7,1);
        int32 Ref=Walk.Doors.IndexOfByPredicate([&](const FPortal& D){
           return D.Extra==Label&&(Up?D.From:D.To)==Station;
        });
        if(Ref<0)continue;
        const auto& D=Walk.Doors[Ref];
        auto& Flight=Flights.AddDefaulted_GetRef();
        Flight.Mesh=Mesh;Flight.Door=Ref;Flight.Base=Mesh->GetComponentLocation();
        const double Rise=Walk.Floors[D.To].Z-Walk.Floors[D.From].Z;
        const double Count=FMath::Max(1,FMath::RoundToInt(FMath::Abs(Rise)/.157));
        const FVector2D Dir=(D.Q-D.P).GetSafeNormal();
        Flight.Pitch=FVector(Dir.Y*D.Run,Dir.X*D.Run,Rise)*(100./Count);
        Flight.Frequency=(D.Q-D.P).Size()/(D.Duration-.547)*Count/D.Run;
        continue;
    }
    const bool Gate=Group.StartsWith(TEXT("APMGate"));
    const bool Leaf=Group.StartsWith(TEXT("APMDoor"));
    const bool Cab=Group.StartsWith(TEXT("APMCab"));
    if(!Gate&&!Leaf&&!Cab)continue;
    auto& Part=Cars.AddDefaulted_GetRef();
    Part.Mesh=Mesh;Part.Station=Station;Part.Base=Mesh->GetComponentLocation();
    Part.Orientation=Mesh->GetComponentQuat();
    Part.Platform=Gate;
    Part.Side=Group.Mid(Cab?6:7,1)==TEXT("L")?-1:1;
    if(Gate||Leaf)Part.Slide=Group.EndsWith(TEXT("M"))?-1:1;
 }
 for(int32 N=0;N<5;N++){
    auto* C=NewObject<UPointLightComponent>(&Fly);
    C->SetMobility(EComponentMobility::Movable);
    C->SetCastShadows(false);C->SetIntensityUnits(ELightUnits::Candelas);
    C->SetAttenuationRadius(592.f);C->SetIntensity(0.f);
    C->SetVisibility(false);C->SetSourceRadius(26.f);C->SetSoftSourceRadius(38.f);
    C->SetSpecularScale(.29f);C->SetLightColor(FLinearColor(.83f,.928f,1.f));
    Fly.AddInstanceComponent(C);C->RegisterComponent();
    Ceiling.Add(C);
 }
 UE_LOG(LogTemp,Display,TEXT("PVG_SHUTTLE groups=%d flights=%d lights=%d"),Cars.Num(),Flights.Num(),Ceiling.Num());
}
void FShuttle::StepFlights(const FVector& Eye,double Dt,int32 Active)
{
 Seconds+=Dt;
 for(const auto& Flight:Flights){
    if(!Flight.Mesh.IsValid()||(Flight.Door!=Active&&FVector::DistSquared(Eye,Flight.Base)>1.1e8))continue;
    const double Phase=FMath::Frac(Seconds*Flight.Frequency)-.5;
    Flight.Mesh->SetWorldLocation(Flight.Base+Flight.Pitch*Phase);
 }
}
void FShuttle::Animate(AAtlasFly& Fly,const FWalk& Walk,const FPortal& D,double Time)
{
 using namespace ShuttleMath;
 const double Dwell=D.Lead;
 const double TripSeconds=D.Duration-2.*Dwell;
 Progress=Position((Time-Dwell)/TripSeconds,Motor);
 const double Close=Ramp((Time-.77)/1.115);
 const double Open=Ramp((Time-D.Duration+1.806)/1.187);
 Closed=Close*(1.-Open);
 const bool Start=From==INDEX_NONE;
 From=D.From;To=D.To;Side=D.Run<0.?-1:1;
 const auto Delta=D.Q-D.P;
 // Same vertical easement as the tube mesh. A single rigid transform keeps
 // all doors, windows and passenger positions on the grade, including the end cars.
 const double Grade=FMath::Clamp((FMath::Min(Progress,1.-Progress)-.06)/.26,0.,1.);
 const double Height=-4.50*Ramp(Grade);
 const double Slope=-4.50*6.*Grade*(1.-Grade)*(Progress<.5?1.:-1.)/(.26*Delta.Y);
 const FQuat Tilt=FRotator(FMath::RadiansToDegrees(FMath::Atan(Slope)),0.,0.).Quaternion();
 const FVector Center((D.P.Y-D.Bay)*100.,D.P.X*100.,Walk.Floors[D.From].Z*100.);
 const FVector Drift=FVector(Delta.Y*Progress,Delta.X*Ramp(Progress),Height)*100.;
 const FVector Rider(D.Bay*100.,0.,0.);
 Translation=Drift+Tilt.RotateVector(Rider)-Rider;
 // Two station copies agree exactly at the end points. Only one consist runs
 // between them. The far platform screen is closed before it becomes visible.
 for(const auto& Part:Cars){
    if(Part.Side!=Side||(Part.Station!=From&&Part.Station!=To))continue;
    auto* C=Part.Mesh.Get();if(!C)continue;
    if(Part.Station==To&&!Part.Platform){
       if(Start)C->SetVisibility(false);
       continue;
    }
    double Door=Part.Platform?(Part.Station==From?Close:1.-Open):Closed;
    FVector Location=Part.Base;
    Location.X-=Door*Part.Slide*89.2;
    if(Part.Platform)C->SetWorldLocation(Location);
    else C->SetWorldLocationAndRotation(Center+Drift+Tilt.RotateVector(Location-Center),Tilt*Part.Orientation);
 }
 // The lamps travel in site space with the carriage, independent of the terminal light pools.
 const float Blend=float(Ramp(FMath::Min(Progress,1.-Progress)*110.));
 for(int32 I=0;I<Ceiling.Num();++I){
    auto* C=Ceiling[I].Get();if(!C)continue;
    const double Along=double(I-2)*3.84;
    FVector P((D.P.Y+Along)*100.,(D.P.X+Side*.106)*100.,(Walk.Floors[From].Z+2.209)*100.);
    C->SetWorldLocation(Center+Drift+Tilt.RotateVector(P-Center));
    C->SetVisibility(Blend>.001f);
    C->SetIntensity(float(19.6*Fly.LampFactor)*Blend);
 }
}
void FShuttle::Reset()
{
 if(From>=0)for(const auto& Part:Cars){
    if(Part.Side!=Side||(Part.Station!=From&&Part.Station!=To))continue;
    if(auto* C=Part.Mesh.Get()){C->SetWorldLocationAndRotation(Part.Base,Part.Orientation);C->SetVisibility(true);}
 }
 for(auto& Ref:Ceiling)if(auto* Light=Ref.Get())Light->SetVisibility(false);
 From=To=INDEX_NONE;Side=0;Progress=Closed=Motor=0.;Fast=FreeLook=false;
 Translation=FVector::ZeroVector;
}
}
