#include "AtlasFly.h"
#include "GameFramework/PlayerController.h"
#include "InputCoreTypes.h"

float AAtlasFly::UiScale(float W,float H){
 return FMath::Min(H/960.f,W/1400.f);
}
FVector2D AAtlasFly::DirectoryOrigin(float W,float H){
 return FVector2D(.5*W,.5*H)-FVector2D(640.,401.)*UiScale(W,H);
}
bool AAtlasFly::ReadPointer(APlayerController* PC,float& X,float& Y) const {
 if(SelfTest||WalkTest||OptionsTest||GroundTest){
    X=float(TestPoint.X);Y=float(TestPoint.Y);
    return true;
 }
 return PC->GetMousePosition(X,Y);
}
void AAtlasFly::ToggleDirectory(APlayerController* PC,bool On){
 ToggleMap(PC,On); // Use identical input capture and mouse focus for both panels.
 bMap=false;
 bDirectory=On;
 if(On){
    PC->CurrentMouseCursor=EMouseCursor::Default;
    HoverItem=-1;
    float X=0,Y=0;
    if(ReadPointer(PC,X,Y))LastPointer={X,Y};
    Selection=0;
    for(int32 i=0;i<ViewCount();++i)if(DirectoryId(i)==Shot)Selection=i;
 }
}
void AAtlasFly::HandleDirectory(APlayerController* PC){
 int32 W=0,H=0;
 PC->GetViewportSize(W,H);
 if(W<=0||H<=0)return;
 float X=0,Y=0;
 const int32 Rows=ViewRows(),Cols=ViewCols();
 const double DX=ViewWidth(),DY=ViewHeight();
 HoverItem=-1;
 if(ReadPointer(PC,X,Y)){
   const auto Here=FVector2D(X,Y);
   const auto P=(Here-DirectoryOrigin(W,H))/UiScale(W,H)-FVector2D(25,143);
   if(P.X>=0.&&P.Y>=0.&&P.X<DX*Cols&&P.Y<DY*Rows){
      const int32 Col=FMath::FloorToInt(P.X/DX);
      const int32 Row=FMath::FloorToInt(P.Y/DY);
      if(P.X-Col*DX<DX-11&&Col*Rows+Row<ViewCount())HoverItem=Col*Rows+Row;
   }
   if(HoverItem>=0 && (Here-LastPointer).Size()>1.)Selection=HoverItem;
   LastPointer=Here;
 }
 PC->CurrentMouseCursor=HoverItem>=0?EMouseCursor::Hand:EMouseCursor::Default;
 auto Hit=[PC](const FKey& K){return PC->WasInputKeyJustPressed(K);};
 if(Hit(EKeys::L))Grade((LightMode+1)%3);
 int Col=Selection/Rows,Row=Selection%Rows;
 if(Hit(EKeys::Right)||Hit(EKeys::D))Col=(Col+1)%Cols;
 if(Hit(EKeys::Left)||Hit(EKeys::A))Col=(Col+Cols-1)%Cols;
 if(Hit(EKeys::Up)||Hit(EKeys::W)||Hit(EKeys::MouseScrollUp))Row=(Row+Rows-1)%Rows;
 if(Hit(EKeys::Down)||Hit(EKeys::S)||Hit(EKeys::MouseScrollDown))Row=(Row+1)%Rows;
 Selection=FMath::Clamp(Col*Rows+Row,0,ViewCount()-1);
 const bool Clicked=Hit(EKeys::LeftMouseButton)&&HoverItem>=0;
 if(Clicked||Hit(EKeys::Enter)){
    if(Clicked)Selection=HoverItem;
    const int32 To=DirectoryId(Selection);
    ToggleDirectory(PC,false);bIndoorGallery=false;Go(To);
 }
}
