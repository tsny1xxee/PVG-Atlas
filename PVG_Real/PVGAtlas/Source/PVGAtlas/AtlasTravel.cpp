#include "AtlasFly.h"
#include "Passenger.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "GameFramework/PlayerController.h"
#include "InputCoreTypes.h"

namespace Passenger
{
int32 FWalk::FindLevel(FVector Eye,bool Walkable)const
{
 const V2 P(Eye.Y*.01,Eye.X*.01);
 const double Z=Eye.Z*.01;
 int32 Best=INDEX_NONE;
 double Gap=Walkable?10000.:15.;
 for(int32 I=0;I<Floors.Num();++I){
    const auto& F=Floors[I];
    double HeightGap=FMath::Abs(Z-F.Z-1.645);
    if(HeightGap>=Gap)continue;
    if(Walkable){
       if(!F.Contains(P)||(Guide.Ready&&Locate(I,P)<0))continue;
    }else if(!F.Bounds.ExpandBy(9.).IsInsideOrOn(P))continue;
    Best=I;Gap=HeightGap;
 }
 return Best;
}

}
void AAtlasFly::SwitchTravel(APlayerController* PC)
{
 if(!Walk)return;
 bAutoTour=false;Motion=FVector::ZeroVector;
 if(Walk->Active){
    const bool Through=Prefs.V[AtlasPrefs::ClipFree]!=0;
    const auto Eye=GetActorLocation();
    const auto Rot=GetActorRotation();
    const int32 Jet=Walk->Air.Active;
    Walk->Leave(*this);
    if(Jet>=0&&Through){Walk->Air.Show(Jet);Walk->Air.OpenDoors(1.);}
    if(!Through){Go(0);Welcome=6.f;return;}
    Yaw=Rot.Yaw;Pitch=Rot.Pitch;Shot=0;
    SetActorLocationAndRotation(Eye,FRotator(Pitch,Yaw,0.));
    Speed=7.f;Welcome=7.f;LabelTime=4.f;
    Place=TEXT("穿墙飞行    /    V 原地降落");
 }else Walk->Land(*this);
 if(PC&&PC->PlayerCameraManager)PC->PlayerCameraManager->SetGameCameraCutThisFrame();
}
void AAtlasFly::LookInput(APlayerController* PC,float& X,float& Y)
{
 PC->GetInputMouseDelta(X,Y);
 if(IgnoreMouse>0){--IgnoreMouse;X=Y=0.f;return;}
 Prefs.Mouse(X,Y);
}

// Shared sheet for the floor plan, the airfield and the two viewpoint lists.
// Selecting a tab never teleports the player. Only a destination can do that.
enum class ENavPanel : int32 { Closed,Floor,Airport,Inside,Outside,InteriorViews };
bool AAtlasFly::IsNavigating()const{
 return bMap||bDirectory||(Walk&&(Walk->Menu||Walk->Map));
}
void AAtlasFly::Navigation(APlayerController* PC,int32 Mode)
{
 const auto Page=ENavPanel(Mode);
 HoverNav=-1;
 bIndoorGallery=Page==ENavPanel::InteriorViews&&Walk&&!Walk->PhotoViews.IsEmpty();
 if(Walk){
    if(Walk->Finding)Walk->SetPage(Walk->Group);
    Walk->Map=Walk->Menu=Walk->Help=false;
    Walk->Drift=FVector2D::ZeroVector;
    Walk->Speed=0.;
    if(Page==ENavPanel::Floor&&Walk->Indoors()){Walk->Panel(*this,PC,2);return;}
    if(Page==ENavPanel::Inside){Walk->Panel(*this,PC,1);return;}
 }
 if(Page==ENavPanel::Outside||Page==ENavPanel::Inside||Page==ENavPanel::InteriorViews)ToggleDirectory(PC,true);
 else ToggleMap(PC,Page!=ENavPanel::Closed);
}
int32 AAtlasFly::NavHit(FVector2D P)const
{
 if(P.Y< -67.||P.Y>= -9.)return -1;
 if(P.X>=0&&P.X<195)return 0;
 if(P.X>=199&&P.X<394)return 1;
 if(P.X>=465&&P.X<640)return 2;
 if(P.X>=644&&P.X<819)return 3;
 if(P.X>=1140&&P.X<1280)return 4;
 if(P.X>=823&&P.X<979&&(bDirectory||(Walk&&Walk->Menu)))return 5;
 return -1;
}
bool AAtlasFly::InputNavigation(APlayerController* PC,float Dt)
{
 auto Key=[PC](const FKey& K){return PC->WasInputKeyJustPressed(K);};
 const bool Search=Walk&&(Key(EKeys::F3)||(Key(EKeys::F)&&(PC->IsInputKeyDown(EKeys::LeftControl)||PC->IsInputKeyDown(EKeys::RightControl))));
 const bool Open=IsNavigating();
 const bool Inside=Walk&&Walk->Indoors();
 const bool Places=bDirectory||(Walk&&Walk->Menu);
 const bool Typing=Walk&&Walk->Menu&&Walk->Finding;
 const int32 DefaultMap=Inside?1:2;
 const int32 DefaultViews=Inside?5:4;
 const int32 QuickList=Inside?3:4;
 if(Search){
    if(!Walk->Menu)Navigation(PC,3);
    if(Typing)Walk->SetPage(Walk->Group);else Walk->Search();
    return true;
 }
 if(Walk&&Walk->Air.Open()&&(!Open||Walk->Map)&&Key(EKeys::C)){
    if(Walk->Map&&Walk->Air.SeatChart)Navigation(PC,0);
    else{
       Navigation(PC,1);
       Walk->Air.SeatChart=true;Walk->Air.MarkGoal();
    }
    return true;
 }
 if(!Open){
    if(Key(EKeys::Escape)){Settings(PC,true);return true;}
    if(Key(EKeys::M)){Navigation(PC,DefaultMap);return true;}
    if(Key(EKeys::G)){Navigation(PC,QuickList);return true;}
    if(Key(EKeys::V)){SwitchTravel(PC);return true;}
    return false;
 }
 if(Key(EKeys::Escape)){
    if(Typing)Walk->SetPage(Walk->Group);
    else Navigation(PC,0);
    return true;
 }
 if(!Typing){
    if(Key(EKeys::M)){Navigation(PC,0);return true;}
    if(Key(EKeys::G)){Navigation(PC,Places?0:QuickList);return true;}
    if(Key(EKeys::Tab)){Navigation(PC,Places?DefaultMap:DefaultViews);return true;}
    if(Key(EKeys::Z)){
       if(Places)Navigation(PC,!bDirectory?5:bIndoorGallery?4:3);
       else if(Inside)Navigation(PC,bMap?1:2);
       else Plan=FAtlasPlan();
       return true;
    }
 }
 int32 W=0,H=0;PC->GetViewportSize(W,H);
 float X=0,Y=0;
 HoverNav=-1;
 if(W>0&&H>0&&ReadPointer(PC,X,Y)){
    const FVector2D Local=(FVector2D(X,Y)-DirectoryOrigin(W,H))/UiScale(W,H);
    HoverNav=NavHit(Local);
 }
 if(HoverNav>=0&&Key(EKeys::LeftMouseButton)){
    switch(HoverNav){
       case 0:if(Places)Navigation(PC,DefaultMap);break;
       case 1:if(!Places)Navigation(PC,DefaultViews);break;
       case 2:if(Places)Navigation(PC,5);else if(Inside)Navigation(PC,1);else Plan=FAtlasPlan();break;
       case 3:if(Places)Navigation(PC,4);else Navigation(PC,2);break;
       case 4:Navigation(PC,0);break;
       case 5:Navigation(PC,3);break;
    }
    return true;
 }
 if(bDirectory)HandleDirectory(PC);
 else if(bMap)HandleMap(PC,Dt);
 else if(Walk)Walk->MenuInput(*this,PC,Dt);
 if(HoverNav>=0&&IsNavigating())PC->CurrentMouseCursor=EMouseCursor::Hand;
 return true;
}
