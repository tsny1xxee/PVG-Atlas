#include "Passenger.h"
#include "AtlasFly.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Camera/CameraComponent.h"
#include "Engine/StaticMesh.h"
#include "EngineUtils.h"

namespace Passenger
{
// Diagnostic close-ups use existing placed people, lights and clothing.
void FWalk::PeopleShot(AAtlasFly& Fly,int32 Id)
{
 static const TCHAR* Person[]={TEXT("Concierge0"),TEXT("Dispatch0"),TEXT("Dispatch1"),
   TEXT("PhoneGuest0"),TEXT("PhoneGuest1"),TEXT("Reader0"),TEXT("Reader1"),TEXT("Photographer0"),TEXT("Photographer1"),
   TEXT("PhoneGuest2"),TEXT("PhoneGuest3"),TEXT("PhoneGuest4"),TEXT("Reader2"),TEXT("Reader3"),TEXT("Reader4"),
   TEXT("NPC_GroundCrew"),TEXT("Variant0"),TEXT("Variant1"),TEXT("Variant2"),TEXT("Variant3"),TEXT("Variant4"),TEXT("Variant5"),
   TEXT("Variant6"),TEXT("Variant7"),TEXT("Variant8"),TEXT("Variant9"),TEXT("Variant10"),TEXT("Variant11"),
   TEXT("Variant12"),TEXT("Variant13")};
 const int32 K=(Id-6000)%30,V=(Id-6000)/30;
 if(K>=UE_ARRAY_COUNT(Person))return;
 const FString Wanted=K==15?(V>=8?TEXT("NPC_GroundCrew2"):V>=4?TEXT("NPC_GroundCrew1"):TEXT("NPC_GroundCrew")):
   (V>=8&&K>=16&&K<20?FString::Printf(TEXT("Variant%d_people"),14+K-16):FString(Person[K])+TEXT("_people"));
 Enter(Fly,100);
 for(TActorIterator<AActor> It(Fly.GetWorld());It;++It){
    auto* C=It->FindComponentByClass<UInstancedStaticMeshComponent>();
    if(!C||!C->GetStaticMesh()||C->GetStaticMesh()->GetName()!=Wanted||C->GetInstanceCount()==0)continue;
    const int N=C->GetInstanceCount();
    int32 Pick=(V/4)*97+(V==0?0:K%3+3);
    FTransform T;C->GetInstanceTransform(FMath::Min(Pick%N,N-1),T,true);
    FVector P=T.GetLocation()*.01;
    const double Stature=C->GetStaticMesh()->GetBoundingBox().Max.Z*.01*T.GetScale3D().Z;
    const double Sign=V%2==0?1.:-1.;
    const bool Full=V%4==3;
    const bool Wide=V%4==2||Full;
    const bool Staff=K<=2;
    double FaceZ=P.Z+Stature-(Stature>1.49?.129:.158);
    double Dist=Full?3.18:Staff?1.652:Wide?1.722:1.174;
    double Azimuth=(V%4==0?9.1:V%4==1?33.3:18.2)*Sign;
    auto Facing=T.GetRotation().Rotator().Yaw;
    FVector Eye=P+FRotator(0.,Facing+Azimuth,0.).Vector()*Dist;
    Eye.Z=Full?P.Z+1.111:FaceZ+(V%4==0?.043:Wide?.076:-.043);
    FVector Aim=P+FRotator(0.,Facing,0.).Vector()*.056;
    Aim.Z=Full?P.Z+Stature*.518:FaceZ-(Wide?.239:.083);
    FRotator Rot=(Aim-Eye).Rotation();
    int32 Deck=-1;double Best=1.e9;
    for(int I=0;I<Floors.Num();++I){
       const auto& Level=Floors[I];
       double D=FMath::Abs(P.Z-Level.Z)+Level.Bounds.ComputeSquaredDistanceToPoint(V2(P.Y,P.X));
       if(D<Best){Best=D;Deck=I;}
    }
    if(Deck>=0)Here=Deck;
    Air.Clear();Pos=V2(Eye.Y,Eye.X);Fly.Yaw=Rot.Yaw;Fly.Pitch=Rot.Pitch;Fly.Shot=Id;
    Fly.SetActorLocationAndRotation(Eye*100.,Rot);
    double Width=Wide?(Full?3.714:1.681):.905;
    Fly.Lens=2.*FMath::RadiansToDegrees(FMath::Atan(Width*.5/(Dist-.062)));
    Fly.Optics->SetFieldOfView(Fly.Lens);Lights(Fly,.05f,true);
    UE_LOG(LogTemp,Display,TEXT("PVG_PORTRAIT %d %s distance=%.2f level=%d"),Id,*Wanted,Dist,Deck);
    return;
 }
 Fly.Shot=Id;
 UE_LOG(LogTemp,Warning,TEXT("PVG_PORTRAIT missing %s"),*Wanted);
}
}
