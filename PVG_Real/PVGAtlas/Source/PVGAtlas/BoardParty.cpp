#include "Passenger.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Algo/BinarySearch.h"

namespace Passenger
{
static double SmoothPassenger(double A){
 A=FMath::Clamp(A,0.,1.);
 return A*A*(3.-2.*A);
}
static int32 PassengerSeat(const FBoardPath& Plane,int32 K){
 return Plane.Rows[K?4:7].Letters.Find(K?TEXT("D"):TEXT("C"));
}

void FBoarding::PrepareGuests(FWalk& Walk)
{
 // The two fellow travellers join the existing animated ISMs. Their
 // short-lived instances are appended after the terminal crowd.
 for(int32 K=0;K<2;++K){
    const FString Key=K?TEXT("PacePhotographer2"):TEXT("PacePhoneGuest");
    const auto* Person=Walk.Motion.FindByPredicate([&](const auto& M){return M.Key==Key&&M.Mesh.IsValid();});
    if(!Person)continue;
    auto& G=Guests[K];
    G.Mesh=Person->Mesh;
    G.Row=K?4:7;
    for(auto& D:Paths)if(D.Rows.IsValidIndex(G.Row)){
        const int32 J=PassengerSeat(D,K);
        if(J>=0)D.Rows[G.Row].Available.Remove(J);
    }
 }
}

void FBoarding::ClearGuests()
{
 for(auto& Guest:Guests){
    auto* Component=Guest.Mesh.Get();
    if(Component&&Guest.Instance>=0&&Guest.Instance<Component->GetInstanceCount())
        Component->RemoveInstance(Guest.Instance);
    Guest.Instance=-1;
 }
 GuestTime=0.;Distances.Reset();
}
void FBoarding::StartGuests()
{
 if(!Paths.IsValidIndex(Shown))return;
 const auto& D=Paths[Shown];
 for(int32 I=0;I<D.Bridge.Num();++I){
    const double Length=I==0?0.:V2::Distance(D.Bridge[I].P,D.Bridge[I-1].P);
    Distances.Add(I?Distances.Last()+Length:0.);
 }
 Distances.Add(Distances.Last()+V2::Distance(D.Bridge.Last().P,D.At(D.Aisles[0],D.Cross[0])));
 for(int32 K=0;K<2;++K){
    auto& Guest=Guests[K];
    if(!Guest.Mesh.IsValid()||!D.Rows.IsValidIndex(Guest.Row))continue;
    Guest.Chair=PassengerSeat(D,K);
    if(Guest.Chair<0)continue;
    Guest.Progress=K?6.36:11.38;
    Guest.Settle=0.;Guest.Phase=K?2.1:.38;
    if(!Open()||Validated){
       Guest.Progress=Distances.Last()+D.Rows[Guest.Row].S-D.Cross[0]-.163;
       Guest.Settle=1.;
    }
 }
 StepGuests(D.Bridge[0].P,0.,true);
}
void FBoarding::StepGuests(V2 Position,double Dt,bool Force)
{
 if(!Paths.IsValidIndex(Shown)||Distances.Num()<2)return;
 const auto& D=Paths[Shown];
 const double Entry=Distances.Last(),Aisle=D.Aisles[0],Front=D.Cross[0];
 const int32 Last=D.Bridge.Num()-1;
 // Use the player's projection only while walking forward. A traveller can
 // continue independently when the player pauses or turns around.
 double Player=0.;
 if(Validated&&Open()){
    if(Hit.Lane>Last+1)Player=Entry+FMath::Max(0.,D.Local(Position).Y-Front);
    else if(Hit.Lane==Last+1)Player=FMath::Lerp(Distances[Last],Entry,Hit.T);
    else if(Hit.Lane>=2)Player=FMath::Lerp(Distances[Hit.Lane-1],Distances[Hit.Lane],Hit.T);
    else Player=FMath::Min(Distances[1],V2::Distance(Position,D.Bridge[0].P));
 }
 auto At=[&](double S,V2& XY,double& Up){
    if(S>=Entry){XY=D.At(Aisle,Front+S-Entry);Up=D.Sill;return;}
    int32 I=FMath::Clamp(Algo::UpperBound(Distances,S)-1,0,Last);
    const auto& P=D.Bridge[I];
    double Blend=FMath::Clamp((S-Distances[I])/FMath::Max(.0001,Distances[I+1]-Distances[I]),0.,1.);
    XY=FMath::Lerp(P.P,I<Last?D.Bridge[I+1].P:D.At(Aisle,Front),Blend);
    Up=FMath::Lerp(P.Z,I<Last?D.Bridge[I+1].Z:D.Sill,Blend);
 };
 GuestTime+=Dt;
 for(int32 K=0;K<2;++K){
    auto& Guest=Guests[K];
    auto* Actor=Guest.Mesh.Get();
    if(!Actor||Guest.Chair<0||(!Force&&Guest.Settle>=1.))continue;
    const auto& R=D.Rows[Guest.Row];
    const double Limit=Entry+R.S-Front-.163;
    double Gain=1.277+.071*K+.062*FMath::Sin(GuestTime*.94+K*1.6);
    if(Guest.Progress>Entry-1.)Gain*=.836;
    const double Advance=FMath::Min(Limit,FMath::Max(Guest.Progress+Dt*Gain,Player+(K?3.47:7.44)));
    if(Advance>=Limit-.001)Guest.Settle=FMath::Min(1.,Guest.Settle+Dt*(Pace>2.3?1.71:.819));
    Guest.Phase=FMath::Fmod(Guest.Phase+(Advance-Guest.Progress)*2.*PI/(K?1.281:1.224),2.*PI);
    Guest.Progress=Advance;
    V2 XY,Next,Before;
    double FloorHeight,Z1,Z2;
    At(Advance,XY,FloorHeight);At(Advance+.46,Next,Z1);At(Advance-.35,Before,Z2);
    const double S=Guest.Settle,Side=R.X[Guest.Chair]<Aisle?-1.:1.;
    const double Rotation=FMath::RadiansToDegrees(FMath::Atan2(Next.X-Before.X,Next.Y-Before.Y));
    const double Yaw=Rotation-Side*180.*SmoothPassenger(S/.692);
    const double SideStep=SmoothPassenger(S/.81);
    XY=FMath::Lerp(XY,D.At(R.X[Guest.Chair],R.S-.125),SideStep);
    double Sit=SmoothPassenger((S-.316)/.684);
    const double Scale=K?.968:.984;
    const FVector BasePoint(XY.Y*100.,XY.X*100.,(FloorHeight+.018)*100.);
    const FTransform Pose(FRotator(0,Yaw,0.),BasePoint,FVector(Scale-.093*SideStep,Scale-.172*SideStep,Scale));
    if(Guest.Instance<0)Guest.Instance=Actor->AddInstance(Pose,true);
    else Actor->UpdateInstanceTransform(Guest.Instance,Pose,true,false,true);
    double Stride=Sit>0.?-Sit:1.-SmoothPassenger(S/.322);
    Actor->SetCustomDataValue(Guest.Instance,0,float(Guest.Phase),false);
    Actor->SetCustomDataValue(Guest.Instance,1,float(Stride),true);
 }
}
}
