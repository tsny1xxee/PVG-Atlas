#include "AtlasFly.h"
#include "Passenger.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/KismetSystemLibrary.h"
#include "InputCoreTypes.h"

void AAtlasFly::Settings(APlayerController* PC,bool Open)
{
 using namespace AtlasPrefs;
 auto& S=Prefs;
 S.Confirm=S.Drag=S.Hover=-1;S.Hold=S.Repeat=0.f;S.RepeatDirection=0;
 S.Open=Open;
 const bool Tour=bAutoTour;
 ToggleMap(PC,Open);bMap=false;bAutoTour=Tour;
 PC->CurrentMouseCursor=EMouseCursor::Default;
 if(Open){
    S.Page=S.Row=0;S.Action=Resume;S.Pointer=FVector2D(-1000.,-1000.);
    if(Walk){Walk->Help=false;if(!Walk->Airborne){Walk->Drift=FVector2D::ZeroVector;Walk->Speed=0.;}}
    return;
 }
 if(Walk&&!Walk->Active&&!S.V[ClipFree]&&(GetActorLocation().Z<160.||Walk->Enclosed(GetActorLocation()))){
    bAutoTour=false;Go(0);
 }
 SaveOptions();
 if(!S.V[Hud])Info=false;
 if(Walk&&Walk->Active){
    Walk->Invite=Info?5.:0.;
    if(S.WriteFailed){Walk->Toast=TEXT("无法写入设置，仅本次生效");Walk->ToastAge=4.f;}
 }else{
    Welcome=Info?5.f:0.f;
    if(S.WriteFailed){Place=TEXT("无法写入设置，仅本次生效");LabelTime=4.f;}
 }
}

void AAtlasFly::SettingsInput(APlayerController* PC,float Dt)
{
 using namespace AtlasPrefs;
 auto& S=Prefs;
 auto Hit=[PC](const FKey& K){return PC->WasInputKeyJustPressed(K);};
 auto Held=[PC](const FKey& K){return PC->IsInputKeyDown(K);};
 const bool Click=Hit(EKeys::LeftMouseButton);
 const bool Enter=Hit(EKeys::Enter);
 const bool Shift=Held(EKeys::LeftShift)||Held(EKeys::RightShift);
 const int32 Wheel=int32(Hit(EKeys::MouseScrollUp))-int32(Hit(EKeys::MouseScrollDown));
 int32 W=0,H=0;PC->GetViewportSize(W,H);
 float X=0,Y=0;
 const bool PointerOK=W>2&&H>2&&ReadPointer(PC,X,Y);
 const FVector2D P=PointerOK?(FVector2D(X,Y)-Origin(W,H))/Scale(W,H):FVector2D(-1000.,-1000.);
 const bool Moved=FVector2D::DistSquared(P,S.Pointer)>1.;
 S.Pointer=P;
 auto In=[&](double A,double B,double C,double D){return P.X>=A&&P.X<A+C&&P.Y>=B&&P.Y<B+D;};
 auto Hand=[PC](){PC->CurrentMouseCursor=EMouseCursor::Hand;};
 PC->CurrentMouseCursor=EMouseCursor::Default;
 if(!Held(EKeys::LeftMouseButton)&&!Click)S.Drag=-1;
 if(S.Confirm>=0){
    const bool No=In(133,464,232,58),Yes=In(407,464,232,58);
    if(Yes||No){Hand();if(Moved||Click)S.ConfirmYes=Yes;}
    if(Hit(EKeys::Left)||Hit(EKeys::Right)||Hit(EKeys::Tab))S.ConfirmYes=!S.ConfirmYes;
    if(Hit(EKeys::Escape)){S.Confirm=-1;return;}
    if(Enter||(Click&&(Yes||No))){
       const int32 Kind=S.Confirm;S.Confirm=-1;
       if(!S.ConfirmYes)return;
       if(Kind==Exit){
          SaveOptions();
          if(!OptionsTest)UKismetSystemLibrary::QuitGame(this,PC,EQuitPreference::Quit,false);
       }else{
          S.Defaults();S.Dirty=true;ApplyOptions();
          S.Row=0;S.Action=Resume;
       }
    }
    return;
 }
 if(Hit(EKeys::Escape)){Settings(PC,false);return;}
 auto ChangePage=[&](int32 N){
    S.Page=(N+Pages)%Pages;S.Row=0;S.Action=Resume;
    S.Drag=-1;S.RepeatDirection=0;S.Hold=0.f;
 };
 auto Act=[&](int32 Which){
    if(Which==Resume){Settings(PC,false);return;}
    S.Confirm=Which;S.ConfirmYes=false;S.Drag=-1;
 };
 if(Hit(EKeys::Tab)||Hit(EKeys::PageDown)||Hit(EKeys::PageUp)){
    ChangePage(S.Page+(Shift||Hit(EKeys::PageUp)?-1:1));return;
 }
 if(Hit(EKeys::R)){Act(AtlasPrefs::Reset);return;}
 const int32 Rows=RowCount(S.Page);
 if(Hit(EKeys::Down)||Hit(EKeys::Up)){
    S.Row=(S.Row+(Hit(EKeys::Down)?1:Rows))%(Rows+1);
    S.Action=Resume;
 }
 auto Change=[&](int32 K,int32 D){
    if(!D)return;
    const auto& C=Choices[K];
    if(K==Minute){
       SetOption(K,(S.V[K]+D*(Shift?60:Wheel?5:1)+1440)%1440);
    }else if(C.Segmented()){
       SetOption(K,(S.V[K]+D+C.Max+1)%(C.Max+1));
    }else SetOption(K,S.V[K]+D*C.Step*(Shift?5:1));
 };
 int32 D=int32(Hit(EKeys::Right))-int32(Hit(EKeys::Left));
 const int32 DirKey=int32(Held(EKeys::Right))-int32(Held(EKeys::Left));
 if(D||!DirKey||DirKey!=S.RepeatDirection){
    S.Hold=0.f;S.Repeat=0.f;S.RepeatDirection=DirKey;
 }else if(S.Row<Rows&&!Choices[First[S.Page]+S.Row].Segmented()){
    S.Hold+=Dt;
    if(S.Hold>.32f&&(S.Repeat-=Dt)<=0.f){D=DirKey;S.Repeat=.053f;}
 }
 if(S.Row==Rows){
    S.Action=(S.Action+D+Actions)%Actions;
    if(Enter||Hit(EKeys::SpaceBar)){Act(S.Action);return;}
 }else{
    const int32 K=First[S.Page]+S.Row;
    if(D)Change(K,D);
    if(Enter||Hit(EKeys::SpaceBar)){
       if(Choices[K].Segmented())Change(K,1);
       else if(K==Minute){
          int32 Next=0;
          for(int32 T:Presets)if(T>S.V[Minute]){Next=T;break;}
          SetOption(Minute,Next?Next:Presets[0]);
       }else Settings(PC,false);
       return;
    }
 }
 auto DragSlider=[&](int32 K){
    const double LeftX=K==Minute?TimeLeft:TrackLeft,RightX=K==Minute?TimeRight:TrackRight;
    const auto& C=Choices[K];
    const double U=FMath::Clamp((P.X-LeftX)/(RightX-LeftX),0.,1.);
    const int32 N=K==Minute?FMath::Min(1439,FMath::RoundToInt(U*1440)):
          C.Min+C.Step*FMath::RoundToInt(U*(C.Max-C.Min)/C.Step);
    SetOption(K,N);Hand();
 };
 if(S.Drag>=0){if(PointerOK)DragSlider(S.Drag);return;}
 if(In(668,26,68,56)){Hand();if(Click){Settings(PC,false);return;}}
 if(In(TabStart,103,TabWidth*Pages,62)){
    Hand();if(Click){ChangePage(int32((P.X-TabStart)/TabWidth));return;}
 }
 for(int32 I=0;I<Actions;++I){
    if(In(ActionLeft[I],778,ActionWidth[I],60)){
       Hand();
       if(Moved){S.Row=Rows;S.Action=I;}
       if(Click){Act(I);return;}
    }
 }
 if(S.Page==0){
    if(In(36,382,700,62)){
       Hand();
       if(Click){SetOption(Minute,Presets[int32((P.X-36)/140)]);S.Row=0;return;}
    }
    if(In(36,188,700,177)){
       if(Moved||Click||Wheel)S.Row=0;
       if(Wheel){Change(Minute,Wheel);return;}
       if(In(36,277,700,86)){
          Hand();
          if(Click){S.Drag=Minute;DragSlider(Minute);return;}
       }else if(In(540,211,177,54)){
          Hand();if(Click){Change(Minute,P.X<628?-1:1);return;}
       }
    }
 }
 for(int32 R=0;R<Rows;++R){
    const int32 K=First[S.Page]+R;
    if(K==Minute)continue;
    const int32 CY=RowY(K);
    if(!In(36,CY-35,700,70))continue;
    const auto& C=Choices[K];
    if(Moved||Click||Wheel)S.Row=R;
    if(Wheel){Change(K,Wheel);return;}
    if(C.Segmented()){
       const double Span=C.Max==1?218.:468.;
       const double Start=718.-Span;
       if(P.X>=Start&&P.X<718.){
          Hand();
          if(Click)SetOption(K,int32((P.X-Start)*(C.Max+1)/Span));
       }else if(C.Max==1){Hand();if(Click)Change(K,1);}
    }else if(P.X>=214.&&P.X<722.){
       Hand();
       if(Click){
          if(P.X<258.)Change(K,-1);
          else if(P.X>595.)Change(K,1);
          else{S.Drag=K;DragSlider(K);}
       }
    }
    return;
 }
 if(Wheel&&S.Row<Rows)Change(First[S.Page]+S.Row,Wheel);
}
