#include "AtlasFly.h"
#include "Camera/CameraComponent.h"
#include "Engine/Texture2D.h"
#include "GameFramework/PlayerController.h"
#include "InputKeyEventArgs.h"
#include "InputCoreTypes.h"

// Explicit -AtlasSelfTest run only. Simulated player input stays in this UE world.
// Headless tests supply pointer coordinates in viewport pixels without moving the desktop cursor.
void AAtlasFly::TestStep(APlayerController* PC){
 const int F=++TestFrame;
 auto Check=[&](const TCHAR* Name,bool Ok){
    if(!Ok)++TestErrors;
    UE_LOG(LogTemp,Display,TEXT("PVG_CHECK %s %s"),Name,Ok?TEXT("PASS"):TEXT("FAIL"));
 };
 auto Key=[&](const FKey& K,bool Down){
    PC->InputKey(FInputKeyEventArgs::CreateSimulated(K,Down?IE_Pressed:IE_Released,Down?1.f:0.f));
 };
 auto Press=[&](int Begin,const FKey& K,int Duration=2){
    if(F==Begin)Key(K,true);if(F==Begin+Duration)Key(K,false);
 };
 int W,H;PC->GetViewportSize(W,H);
 if(F==20)Check(TEXT("level"),Shot==0&&Sun&&Sky&&Air&&PlanTexture&&PlanTexture->GetSizeX()==4096&&Dynamics.Num()>=17);
 Press(22,EKeys::Three);
 if(F==27)Check(TEXT("direct"),Shot==3);
 Press(28,EKeys::Tab);
 if(F==33)Check(TEXT("next"),Shot==4);
 Press(34,EKeys::LeftShift,5);
 Press(35,EKeys::Tab);
 if(F==40)Check(TEXT("reverse"),Shot==3);
 for(int i=0;i<5;++i){
   static constexpr int Strips[]={38,8,39,40,41};
   Press(41+i*5,EKeys::B);
   if(F==45+i*5)Check(TEXT("strip"),Shot==Strips[i]);
 }
 for(int i=0;i<3;++i){
    Press(67+i*8,EKeys::L);
    if(F==71+i*8)Check(TEXT("lighting"),LightMode==(i+1)%3);
 }
 Press(92,EKeys::F);
 if(F==96)Check(TEXT("quality"),Performance);
 Press(97,EKeys::F);
 Press(101,EKeys::H);
 if(F==105)Check(TEXT("help"),!Info);
 Press(106,EKeys::H);
 Press(111,EKeys::Home);
 Press(116,EKeys::W,9);
 Press(116,EKeys::Z,9);
 if(F==128)Check(TEXT("flight"),Shot==0&&GetActorLocation().X>-252000.&&Optics->FieldOfView<56.999f);
 Press(129,EKeys::SpaceBar);
 if(F==139)Check(TEXT("tour"),bAutoTour&&Shot==0&&GetActorLocation().X<-252000.);
 Press(140,EKeys::M);
 if(F==145){
   TestPoint=Plan.Project(FVector2D(-1003,2798),W,H);
   Check(TEXT("map"),bMap&&!bAutoTour&&PC->bShowMouseCursor&&W>0&&H>0);
 }
 Press(147,EKeys::RightMouseButton);
 if(F==151)TestPoint=Plan.Project(FVector2D(-997,-1202),W,H);
 Press(152,EKeys::RightMouseButton);
 if(F==157)Check(TEXT("measure"),Plan.Ruler==2&&FMath::Abs((Plan.Second-Plan.First).Size()-4000.)<.005);
 Press(158,EKeys::C);
 Press(161,EKeys::MouseScrollUp);
 if(F==166){
   Check(TEXT("mapZoom"),Plan.Span<7000.&&Plan.Ruler==0);
   TestPoint=Plan.Project(FVector2D(583.,1234.),W,H);
 }
 Press(167,EKeys::LeftMouseButton);
 if(F==171)Check(TEXT("jump"),!bMap&&!PC->bShowMouseCursor&&FMath::Abs(GetActorLocation().Y-58300.)<.5);
 Press(172,EKeys::G);
 if(F==176)Check(TEXT("gallery"),bDirectory&&!bMap&&PC->bShowMouseCursor);
 Press(177,EKeys::Right);
 Press(181,EKeys::Down);
 Press(185,EKeys::Enter);
 if(F==190)Check(TEXT("galleryKeys"),!bDirectory&&Shot==11);
 Press(191,EKeys::G);
 if(F==196)TestPoint=DirectoryOrigin(W,H)+FVector2D(25+2*308+70,143+37*7+18)*UiScale(W,H);
 Press(198,EKeys::LeftMouseButton);
 if(F==203)Check(TEXT("galleryClick"),!bDirectory&&Shot==54);
 Press(204,EKeys::M);
 Press(209,EKeys::Escape);
 if(F==214)Check(TEXT("mapClose"),!bMap&&!bDirectory);
 Press(215,EKeys::Home);
 if(F==224){
    Check(TEXT("home"),Shot==0&&GetActorLocation().Equals(FVector(-252000.,-112500.,145000.),.1));
    UE_LOG(LogTemp,Display,TEXT("PVG_CHECK_DONE failures=%d"),TestErrors);
    SelfTest=false;
    FPlatformMisc::RequestExit(false);
 }
}
