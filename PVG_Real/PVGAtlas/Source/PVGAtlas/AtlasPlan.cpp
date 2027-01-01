#include "AtlasFly.h"
#include "Passenger.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "GameFramework/PlayerController.h"
#include "InputCoreTypes.h"

namespace {
 // Local PVGM pavement endpoints; also checked against the generated runway corners.
 const FVector2D PavementEnds[]={
    {-1460.106333,2200.054756},{-1461.439763,-1199.944983},
    {-1000.241070,2800.108538},{-1000.382957,-1199.891460},
    {1258.621768,1801.610490},{1259.713047,-1998.389353},
    {1700.010424,1801.170589},{1699.091457,-1998.829300},
    {3448.146493,201.613812},{3449.687613,-3198.385839}
 };
}
void FAtlasPlan::TestRuler(){
 Cursor=PavementEnds[2]+FVector2D(3.,-3.);Snap(5.);First=Cursor;
 Cursor=PavementEnds[3]+FVector2D(-3.,3.);Snap(5.);Second=Cursor;
 Ruler=2;
}
void FAtlasPlan::Snap(double maxMeters){
 for(const auto& A:PavementEnds){
   if((A-Cursor).Size()<maxMeters){Cursor=A;return;}
 }
}
FVector2D FAtlasPlan::Bounds(double W,double H){
 return FVector2D(FMath::Min(.934*W,1.43*H),FMath::Min(.788*H,.70*W));
}
FVector2D FAtlasPlan::Project(FVector2D Point, double W,double H) const {
 const auto B=Bounds(W,H);
 return FVector2D(.5*W+(Point.X-Mid.X)*B.Y/Span,.486*H-(Point.Y-Mid.Y)*B.Y/Span);
}
FVector2D FAtlasPlan::Inverse(FVector2D Point, double W,double H) const {
 const auto B=Bounds(W,H);
 return Mid+FVector2D(Point.X-.5*W,.486*H-Point.Y)*(Span/FMath::Max(1.,B.Y));
}
void FAtlasPlan::Clamp(){
 Span=FMath::Clamp(Span,320.,14500.);
 Mid.X=FMath::Clamp(Mid.X,-6700.,6750.);
 Mid.Y=FMath::Clamp(Mid.Y,-7120.,6290.);
}
void AAtlasFly::ToggleMap(APlayerController* PC,bool On){
 bMap=On;
 bDirectory=false;
 bAutoTour=false;
 Motion=FVector::ZeroVector;
 if(!PC)return;
 PC->bShowMouseCursor=On;
 if(On){
   FInputModeGameAndUI Input;
   Input.SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock);
   Input.SetHideCursorDuringCapture(false);
   PC->SetInputMode(Input);
   PC->CurrentMouseCursor=EMouseCursor::Crosshairs;
 }else{
   IgnoreMouse=2;
   PC->CurrentMouseCursor=EMouseCursor::Default;
   PC->SetInputMode(FInputModeGameOnly());
 }
}
void AAtlasFly::VisitPoint(FVector2D Target){
 if(Walk&&Walk->Active)Walk->Leave(*this);
 Shot=0;
 const double Height=FMath::Clamp(Plan.Span*.067,105.,730.);
 const double East=FMath::Clamp(Target.X,-6780.,6780.);
 const double North=FMath::Clamp(Target.Y,-6600.,6400.);
 const auto Pos=FVector(FMath::Max(-7110.,North-Height*.867)*100.,East*100.,Height*100.);
 const auto Rot=(FVector(North*100.,East*100.,0)-Pos).Rotation();
 SetActorLocationAndRotation(Pos,Rot,false,nullptr,ETeleportType::TeleportPhysics);
 Yaw=Rot.Yaw; Pitch=Rot.Pitch;Motion=FVector::ZeroVector;
 Speed=Height>125.?64.f:26.f;Lens=61.f;
 Optics->SetFieldOfView(Prefs.BaseFov(Lens));
 if(auto* PC=Cast<APlayerController>(Controller))if(PC->PlayerCameraManager)PC->PlayerCameraManager->SetGameCameraCutThisFrame();
 Place=TEXT("地图选点   /   自由视角");
 LabelTime=4.f;
 UE_LOG(LogTemp,Display,TEXT("PVG_TRAVEL %.1f %.1f %.1f"),East,North,Height);
}
void AAtlasFly::VisitGround(FVector2D Target,double Heading)
{
 if(!Walk||!Walk->GroundMesh.Ready())return;
 Target.X=FMath::Clamp(Target.X,-6850.,6850.);
 Target.Y=FMath::Clamp(Target.Y,-7150.,6850.);
 TArray<Passenger::FGroundFace> Faces;
 Walk->GroundMesh.Gather(Target,.32,-16.,240.,Faces);
 const auto Surface=Passenger::FGroundMesh::Below(Faces,Target,240.);
 if(!Surface.Valid())return;
 if(Walk->Active)Walk->Leave(*this);
 Yaw=Heading;Pitch=-5.;Motion=FVector::ZeroVector;
 const FVector Eye=FVector(Target.Y,Target.X,Surface.Z+Passenger::FGroundMesh::EyeHeight)*100.;
 SetActorLocationAndRotation(Eye,FRotator(Pitch,Yaw,0.),false,nullptr,ETeleportType::TeleportPhysics);
 Walk->Land(*this);
 Optics->SetFieldOfView(Prefs.BaseFov(84.f));
 if(auto* PC=Cast<APlayerController>(Controller))if(PC->PlayerCameraManager)PC->PlayerCameraManager->SetGameCameraCutThisFrame();
}
void AAtlasFly::VisitRunway()
{
 const int32 K=2*NextPavement;
 NextPavement=(NextPavement+1)%5;
 const auto Along=(PavementEnds[K+1]-PavementEnds[K]).GetSafeNormal();
 VisitGround(PavementEnds[K]+Along*126.,FMath::RadiansToDegrees(FMath::Atan2(Along.X,Along.Y)));
}
void AAtlasFly::HandleMap(APlayerController* PC,float Dt){
 auto Hit=[PC](const FKey& K){return PC->WasInputKeyJustPressed(K);};
 auto Press=[PC](const FKey& K){return PC->IsInputKeyDown(K);};
 int32 W=0,H=0; PC->GetViewportSize(W,H);
 if(W<12||H<12)return;
 float X=0,Y=0;
 const auto B=FAtlasPlan::Bounds(W,H);
 Plan.Hover=ReadPointer(PC,X,Y)&&FMath::Abs(X-W*.5)<B.X*.5&&FMath::Abs(Y-H*.486)<B.Y*.5;
 const FVector2D Mouse(X,Y);
 Plan.Cursor=Plan.Inverse(Mouse,W,H);
 if(Hit(EKeys::Home))Plan=FAtlasPlan();
 if(Hit(EKeys::C))Plan.Ruler=0;
 const bool Plus=Hit(EKeys::MouseScrollUp),Minus=Hit(EKeys::MouseScrollDown);
 if(Plus||Minus){
   Plan.Span*=Plus?.776:1./.776;
   Plan.Clamp();
   if(Plan.Hover)Plan.Mid+=Plan.Cursor-Plan.Inverse(Mouse,W,H);
 }
 Plan.Mid.X+=(Press(EKeys::D)-Press(EKeys::A))*Plan.Span*Dt*.68;
 Plan.Mid.Y+=(Press(EKeys::W)-Press(EKeys::S))*Plan.Span*Dt*.68;
 Plan.Clamp();
 PC->CurrentMouseCursor=Plan.Hover?EMouseCursor::Crosshairs:EMouseCursor::Default;
 if(!Plan.Hover)return;
 Plan.Cursor=Plan.Inverse(Mouse,W,H);
 if(Hit(EKeys::LeftMouseButton)){
   const bool OnFoot=Walk&&(Press(EKeys::LeftShift)||Press(EKeys::RightShift));
   ToggleMap(PC,false);
   if(OnFoot)VisitGround(Plan.Cursor,Yaw);
   else VisitPoint(Plan.Cursor);
   return;
 }
 Plan.Snap(10.*Plan.Span/B.Y);
 if(Hit(EKeys::RightMouseButton)){
   if(Plan.Ruler!=1){Plan.First=Plan.Cursor;Plan.Ruler=1;}
   else{Plan.Second=Plan.Cursor;Plan.Ruler=2;}
 }
}
