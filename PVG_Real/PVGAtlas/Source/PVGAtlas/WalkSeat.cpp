#include "Passenger.h"
#include "AtlasFly.h"
#include "GameFramework/PlayerController.h"
#include "Camera/CameraComponent.h"
#include "InputCoreTypes.h"

namespace Passenger
{
void FWalk::CheckSeat(AAtlasFly& Fly)
{
    Chair=INDEX_NONE;
    if(Nearby>=0||OnBelt||!Floors.IsValidIndex(Here)||Fly.Pitch>24.||Speed>2.6)return;
    const auto& F=Floors[Here];
    const FIntPoint Cell=FFloor::SeatCell(Pos);
    const double Angle=FMath::DegreesToRadians(Fly.Yaw);
    const V2 Looking(FMath::Sin(Angle),FMath::Cos(Angle));
    double Score=5.;
    for(int32 X=-1;X<=1;++X)for(int32 Y=-1;Y<=1;++Y){
        auto* Bin=F.Rows.Find(Cell+FIntPoint(X,Y));
        if(!Bin)continue;
        for(int32 I:*Bin){
            const auto& S=F.Chairs[I];
            const V2 Towards=S.Eye-Pos;
            const double Gap=Towards.Size();
            if(Gap<.43||Gap>1.792)continue;
            const V2 Forward=(S.Approach-S.Eye).GetSafeNormal();
            const double Head=(Towards|Looking)/Gap;
            const double Fit=V2::Distance(Pos,S.Approach)+1.48*(1.-Head);
            if(Head<.728||(-(Towards|Forward)/Gap)<.692||Fit>=Score)continue;
            if(!F.Clear(Pos,S.Approach))continue;
            Score=Fit;Chair=I;
        }
    }
}
bool FWalk::Sit(AAtlasFly& Fly,APlayerController* PC,float Dt,float Dx,float Dy)
{
    const bool Use=PC->WasInputKeyJustPressed(EKeys::E)||PC->WasInputKeyJustPressed(EKeys::Enter);
    auto Held=[PC](FKey K){return PC->IsInputKeyDown(K);};
    if(Seat<0){
        if(!Use||Chair<0||Riding>=0||Nearby>=0)return false;
        Seat=Chair;Chair=INDEX_NONE;Invite=0.;Drift=V2::ZeroVector;Speed=Raised=0.;
        SeatYaw=Fly.Yaw;SeatPitch=Fly.Pitch;Rest=0.;Standing=false;
        Sample(TEXT("step_rubber"),.131f);
    }else if(!Standing&&(Use||(Rest>.68&&(Held(EKeys::W)||Held(EKeys::S)||Held(EKeys::A)||Held(EKeys::D))))){
        Standing=true;
    }
    const auto& F=Floors[Here];
    const auto& S=F.Chairs[Seat];
    const V2 Facing=S.Approach-S.Eye;
    double Yaw=FMath::RadiansToDegrees(FMath::Atan2(Facing.X,Facing.Y));
    Rest=FMath::Clamp(Rest+Dt*(Standing?-1.396:1.143),0.,1.);
    auto Smooth=[](double X){X=FMath::Clamp(X,0.,1.);return X*X*(3.-2.*X);};
    const double T1=Smooth(Rest/.46),T2=Smooth((Rest-.46)/.54);
    // The walking centre remains in the clear aisle. The camera moves through
    // the validated approach and then above the cushion. Leave via the same two segments.
    V2 View=FMath::Lerp(FMath::Lerp(Pos,S.Approach,T1),S.Eye,T2);
    double HeightNow=FMath::Lerp(Height,S.Height,Smooth((Rest-.646)/.354));
    const bool Focus=Held(EKeys::RightMouseButton);
    Fly.Optics->SetFieldOfView(FMath::FInterpTo(Fly.Optics->FieldOfView,Focus?47.f:Fly.Prefs.BaseFov(Spots[Current].Fov),Dt,10.6f));
    if(Rest<1.&&!Standing){
        double U=Smooth((Rest-.079)/.746);
        Fly.Yaw=SeatYaw+FMath::FindDeltaAngleDegrees(SeatYaw,Yaw)*U;
        Fly.Pitch=FMath::Lerp(SeatPitch,-2.46,U);
    }else{
        double SpeedLook=.113*Fly.Optics->FieldOfView/84.;
        double A=Fly.Yaw+Dx*SpeedLook+(Held(EKeys::Right)-Held(EKeys::Left))*78.*Dt;
        Fly.Yaw=Yaw+FMath::Clamp(FMath::FindDeltaAngleDegrees(Yaw,A),-128.,128.);
        Fly.Pitch=FMath::Clamp(Fly.Pitch+Dy*SpeedLook+(Held(EKeys::Up)-Held(EKeys::Down))*57.*Dt,-79.,79.);
    }
    FootHeight=HeightNow;
    Fly.SetActorLocationAndRotation(FVector(View.Y*100.,View.X*100.,(F.Z+HeightNow)*100.),FRotator(Fly.Pitch,Fly.Yaw,0.));
    if(Standing&&Rest<=0.){
        Seat=INDEX_NONE;Standing=false;Chair=INDEX_NONE;
        Sample(TEXT("step_rubber"),.181f);
    }
    return true;
}
}
