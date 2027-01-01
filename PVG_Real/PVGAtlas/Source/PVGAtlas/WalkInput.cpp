#include "Passenger.h"
#include "AtlasFly.h"
#include "GameFramework/PlayerController.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Engine/Engine.h"
#include "InputCoreTypes.h"
#include "UnrealClient.h"
#include "HAL/PlatformApplicationMisc.h"
#include "Kismet/KismetSystemLibrary.h"

namespace Passenger
{
static V2 Facing(double Yaw){double Y=FMath::DegreesToRadians(Yaw);return {FMath::Sin(Y),FMath::Cos(Y)};}
static FVector EyeAt(V2 P,double H){return FVector(P.Y*100.,P.X*100.,H*100.);}
static double Hermite(double A){A=FMath::Clamp(A,0.,1.);return A*A*(3.-2.*A);}
static const FKey NumberKeys[]={EKeys::Zero,EKeys::One,EKeys::Two,EKeys::Three,EKeys::Four,EKeys::Five,EKeys::Six,EKeys::Seven,EKeys::Eight,EKeys::Nine};
void FWalk::PrepareDirectory()
{
 Sections={TEXT("精选"),TEXT("T1"),TEXT("T2"),TEXT("S1"),TEXT("S2"),TEXT("到达"),TEXT("行李"),TEXT("换乘"),TEXT("服务"),TEXT("出入口")};
 FacilityLabels={TEXT("全部服务"),TEXT("卫生间"),TEXT("休息与展陈"),TEXT("医护与关爱"),TEXT("餐饮"),TEXT("购物"),TEXT("服务柜台"),TEXT("行李服务")};
 Pages.SetNum(Sections.Num());MenuTags.SetNum(Spots.Num());
 const TCHAR* Key[]={TEXT("Start"),TEXT("Start"),TEXT("EastStart"),TEXT("S1heart"),TEXT("S2heart"),TEXT("T11A"),TEXT("T22A"),TEXT("Wuzhou"),TEXT("Whale"),TEXT("TrainT1")};
 for(int32 K=0;K<10;++K)Quick[K]=100;
 for(int32 I=0;I<Spots.Num();++I){
   const FDestination& S=Spots[I];const auto& Level=Floors[S.Floor];
   FString City=Level.City;
   if(City==TEXT("PVG"))City=S.Pos.X<-102.?TEXT("T1"):S.Pos.X>353.?TEXT("T2"):TEXT("换乘");
   const FString Id=Level.Id;
   const FString Tier=Id==TEXT("Mid")?TEXT("2F"):Id.EndsWith(TEXT("M"))?TEXT("MF"):Id.EndsWith(TEXT("1"))?TEXT("1F"):Id.EndsWith(TEXT("2"))?TEXT("2F"):Id.EndsWith(TEXT("3"))?TEXT("3F"):TEXT("B1");
   MenuTags[I]=City+TEXT(" ")+Tier;
   for(int32 K=1;K<10;++K)if(S.Key==Key[K]){
       Quick[K]=S.Shot;Pages[0].AddUnique(I);
   }
   if(S.Kind==TEXT("view")){PhotoViews.Add(I);continue;}
   if(S.Kind==TEXT("arrivegate"))Pages[5].Add(I);
   else if(S.Kind==TEXT("belt"))Pages[6].Add(I);
   else if(S.Kind==TEXT("door")||S.Kind==TEXT("exit"))Pages[9].Add(I);
   else{
       if(S.Kind==TEXT("arrival"))Pages[5].Add(I);
       if(S.Kind==TEXT("transit")||S.Kind==TEXT("transfer")||S.Kind==TEXT("train"))Pages[7].Add(I);
       if(S.Kind==TEXT("landmark")||S.Kind==TEXT("rest")||S.Kind==TEXT("service")||S.Kind==TEXT("care")||S.Kind==TEXT("desk")||
          S.Kind==TEXT("wc")||S.Kind==TEXT("eat")||S.Kind==TEXT("shop")||S.Kind==TEXT("baggage"))Pages[8].Add(I);
       if(S.Kind==TEXT("landmark")||S.Kind==TEXT("train")||S.Kind==TEXT("start"))Pages[0].AddUnique(I);
       if(S.Kind==TEXT("gate")||S.Kind==TEXT("landmark")||S.Kind==TEXT("start")||S.Kind==TEXT("process")||S.Kind==TEXT("island")||S.Kind==TEXT("arrival")){
          int32 Sector=City==TEXT("T1")?1:City==TEXT("T2")?2:City==TEXT("S1")?3:City==TEXT("S2")?4:0;
          Pages[Sector].AddUnique(I);
       }
   }
 }
 for(int32 K=1;K<=4;++K)Pages[K].StableSort([this](int32 I,int32 J){
    auto Order=[](const FDestination& S){return S.Kind==TEXT("start")?0:S.Kind==TEXT("landmark")?1:S.Kind==TEXT("arrival")?2:S.Kind==TEXT("island")?3:S.Kind==TEXT("process")?4:5;};
    int32 A=Order(Spots[I]),B=Order(Spots[J]);
    if(A!=B||A<5)return A<B;
       if(Spots[I].Key.Len()!=Spots[J].Key.Len())return Spots[I].Key.Len()<Spots[J].Key.Len();
       return Spots[I].Key<Spots[J].Key;
 });
 Pages[6].Sort([this](int32 I,int32 J){return FCString::Atoi(*Spots[I].Key.Mid(4))<FCString::Atoi(*Spots[J].Key.Mid(4));});
 PhotoViews.Sort([this](int32 I,int32 J){return Spots[I].Shot<Spots[J].Shot;});
 SetPage(0);
 BuildTerms();
}
void FWalk::SetPage(int32 Page)
{
 Finding=false;Query.Reset();
 Group=FMath::Clamp(Page,0,Pages.Num()-1);MenuItems=Pages[Group];
 if(Group==8){
    if(FacilityFilter>0){
       MenuItems.RemoveAll([&](int32 K){
          const auto& D=Spots[K];
          bool Keep=false;
          switch(FacilityFilter){
             case 1: Keep=D.Kind==TEXT("wc");break;
             case 2: Keep=D.Kind==TEXT("rest")||D.Name.Contains(TEXT("休息"))||D.Kind==TEXT("landmark");break;
             case 3: Keep=D.Kind==TEXT("care")||D.Name.Contains(TEXT("母婴"));break;
             case 4: Keep=D.Kind==TEXT("eat");break;
             case 5: Keep=D.Kind==TEXT("shop");break;
             case 6: Keep=D.Kind==TEXT("desk")||D.Name.Contains(TEXT("问讯"));break;
             case 7: Keep=D.Kind==TEXT("baggage");break;
          }
          return !Keep;
       });
    }
    auto Near=[&](int32 I){
       const auto& D=Spots[I];double Gap=V2::Distance(D.Pos,Pos);
       return Gap+(D.Floor==Here?0.:173.);
    };
    MenuItems.StableSort([&](int32 I,int32 J){return Near(I)<Near(J);});
 }
 Item=Hover=INDEX_NONE;
 if(!MenuItems.IsEmpty())Item=0;
}
static void FrameWalkMap(FWalk& W)
{
 W.MapFocus=W.Pos;W.Zoom=1.;
 if(!W.Air.Open())return;
 const auto& Path=W.Air.Paths[W.Air.Active];
 FBox2D Scope(ForceInit);
 Scope+=W.Pos;
 for(const auto& L:Path.Lanes){Scope+=L.A.P;Scope+=L.B.P;}
 const auto Size=Scope.GetSize();
 W.Zoom=FMath::Clamp(FMath::Min(1044./(Size.X+4.),447./(Size.Y+4.))/3.17,.23,3.65);
 W.MapFocus=Scope.GetCenter();
}
void FWalk::Panel(AAtlasFly& Fly,APlayerController* PC,int32 Mode)
{
 if(Finding)SetPage(Group);
 Menu=Mode==1;Map=Mode==2;
 Fly.ToggleMap(PC,Mode!=0);Fly.bMap=false;
 Drift=V2::ZeroVector;Speed=0;
 if(!PC)return;
 float X,Y;
 if(Fly.ReadPointer(PC,X,Y))Cursor=V2(X,Y);
 if(Menu)PC->CurrentMouseCursor=EMouseCursor::Default;
 Air.SeatChart=false;
 if(Map)FrameWalkMap(*this);
 Hover=INDEX_NONE;Help=false;
}
void FWalk::MenuInput(AAtlasFly& Fly,APlayerController* PC,float Dt)
{
 int32 W=0,H=0;
 PC->GetViewportSize(W,H);if(W<16||H<16)return;
 const double Z=AAtlasFly::UiScale(W,H);
 float X=0,Y=0;
 const bool Has=Fly.ReadPointer(PC,X,Y);
 auto Local=(V2(X,Y)-AAtlasFly::DirectoryOrigin(W,H))/Z;
 auto Key=[PC](FKey K){return PC->WasInputKeyJustPressed(K);};
 auto Held=[PC](FKey K){return PC->IsInputKeyDown(K);};
 if(Map&&Air.Open()&&Air.SeatChart){SeatMenu(Fly,PC,Local,Has);return;}
 if(Map){
    if(Key(EKeys::MouseScrollUp)||Key(EKeys::Equals))Zoom=FMath::Min(3.79,Zoom*1.316);
    if(Key(EKeys::MouseScrollDown)||Key(EKeys::Hyphen))Zoom=FMath::Max(.154,Zoom/1.316);
    const auto Offset=V2(Held(EKeys::D)-Held(EKeys::A),Held(EKeys::W)-Held(EKeys::S));
    MapFocus+=Offset*(Dt*74./Zoom);
    if(Has&&Held(EKeys::LeftMouseButton)&&!Key(EKeys::LeftMouseButton)){
        MapFocus+=V2(Cursor.X-X,Y-Cursor.Y)/(Z*3.17*Zoom);
    }
    if(Key(EKeys::SpaceBar)||Key(EKeys::RightMouseButton))FrameWalkMap(*this);
    auto Bounds=Floors[Here].Bounds;
    if(Air.Open())for(const auto& Lane:Air.Paths[Air.Active].Lanes){Bounds+=Lane.A.P;Bounds+=Lane.B.P;}
    MapFocus.X=FMath::Clamp(MapFocus.X,Bounds.Min.X-20.,Bounds.Max.X+20.);
    MapFocus.Y=FMath::Clamp(MapFocus.Y,Bounds.Min.Y-20.,Bounds.Max.Y+20.);
    Cursor=V2(X,Y);return;
 }

 bool OnSearch=Has&&Local.X>=212.&&Local.X<648.&&Local.Y>=16.&&Local.Y<76.;
 if(OnSearch&&Key(EKeys::LeftMouseButton)){
    if(!Finding)Search();
    else if(Local.X>587.)SetPage(Group);
    return;
 }
 if(Finding){
    static const FKey Alpha[]={EKeys::A,EKeys::B,EKeys::C,EKeys::D,EKeys::E,EKeys::F,EKeys::G,EKeys::H,EKeys::I,EKeys::J,EKeys::K,EKeys::L,EKeys::M,
       EKeys::N,EKeys::O,EKeys::P,EKeys::Q,EKeys::R,EKeys::S,EKeys::T,EKeys::U,EKeys::V,EKeys::W,EKeys::X,EKeys::Y,EKeys::Z};
    static const FKey Pad[]={EKeys::NumPadZero,EKeys::NumPadOne,EKeys::NumPadTwo,EKeys::NumPadThree,EKeys::NumPadFour,
       EKeys::NumPadFive,EKeys::NumPadSix,EKeys::NumPadSeven,EKeys::NumPadEight,EKeys::NumPadNine};
    if((Held(EKeys::LeftControl)||Held(EKeys::RightControl))&&Key(EKeys::V)){
       FString Entry;FPlatformApplicationMisc::ClipboardPaste(Entry);UseQuery(Entry);return;
    }
    FString Before=Query;
    if(Key(EKeys::BackSpace)&&!Query.IsEmpty())Query.LeftChopInline(1);
    if(Key(EKeys::Delete))Query.Reset();
    for(int32 J=0;J<26;++J)if(Key(Alpha[J])&&Query.Len()<15)Query.AppendChar(TCHAR('A'+J));
    for(int32 J=0;J<10;++J)if((Key(NumberKeys[J])||Key(Pad[J]))&&Query.Len()<15)Query.AppendChar(TCHAR('0'+J));
    if(Before!=Query){Search();return;}
 }else for(int32 J=0;J<10;++J)if(Key(NumberKeys[J]))SetPage(J);
 constexpr int32 PageSize=36;
 int32 Switch=INDEX_NONE;
 Hover=INDEX_NONE;
 int32 Side=0,Page=FMath::Max(0,Item/PageSize);
 const bool OnGuide=Has&&Local.Y>=720.&&Local.Y<=778.&&Local.X>=632.&&Local.X<792.;
 const bool Filter=!Finding&&Group==8&&Has&&Local.Y>=16.&&Local.Y<76.&&Local.X>=694.&&Local.X<=1028.;
 if(Has){
    if(Local.X>=25&&Local.X<1255&&Local.Y>=84&&Local.Y<137)Switch=FMath::FloorToInt((Local.X-25)/123.);
    if(Local.X>=25.&&Local.X<1255&&Local.Y>=162&&Local.Y<702){
        int32 Col=FMath::FloorToInt((Local.X-25)/410.),Row=FMath::FloorToInt((Local.Y-162)/45.);
        int32 Id=Page*PageSize+Col*12+Row;
        if(MenuItems.IsValidIndex(Id))Hover=Id;
    }
    if(Local.Y>718.&&Local.Y<782.&&Local.X>956.&&Local.X<1253.)Side=Local.X<1103.?-1:1;
    if(Hover>=0&&V2::DistSquared(Cursor,V2(X,Y))>1.)Item=Hover;
    Cursor=V2(X,Y);
 }
 PC->CurrentMouseCursor=(Hover>=0||Switch>=0||Side||OnGuide||Filter||OnSearch)?EMouseCursor::Hand:EMouseCursor::Default;
 bool Click=Key(EKeys::LeftMouseButton);
 if(Click&&Switch>=0){SetPage(Switch);return;}
 if(!Finding&&Group==8&&(Key(EKeys::Q)||Key(EKeys::E)||(Click&&Filter))){
    int32 Count=FacilityLabels.Num();
    FacilityFilter=(FacilityFilter+Count+((Key(EKeys::Q)||(Click&&Local.X<859.))?-1:1))%Count;
    SetPage(8);return;
 }
 if(MenuItems.Num()<1)return;
 if(Key(EKeys::Down)||(!Finding&&Key(EKeys::S)))Item++;
 if(Key(EKeys::Up)||(!Finding&&Key(EKeys::W)))Item--;
 if(Key(EKeys::Right)||(!Finding&&Key(EKeys::D)))Item+=12;
 if(Key(EKeys::Left)||(!Finding&&Key(EKeys::A)))Item-=12;
 const int32 PagesN=(MenuItems.Num()+PageSize-1)/PageSize;
 if(PagesN>1){
    if(Key(EKeys::PageDown)||Key(EKeys::MouseScrollDown)||(Click&&Side>0))Item=((Page+1)%PagesN)*PageSize;
    if(Key(EKeys::PageUp)||Key(EKeys::MouseScrollUp)||(Click&&Side<0))Item=((Page+PagesN-1)%PagesN)*PageSize;
 }
 if(Item<0)Item=MenuItems.Num()-1;
 if(Item>=MenuItems.Num())Item=0;
 if(Key(EKeys::SpaceBar)||(Click&&OnGuide)||(Key(EKeys::RightMouseButton)&&Hover>=0)){
    if(!OnGuide&&Hover>=0&&Key(EKeys::RightMouseButton))Item=Hover;
    int32 Dest=MenuItems[Item];
    // Guidance requires a connected passenger floor. Outside it, leave the
    // selection open for Enter instead of moving the player to a fake origin.
    if(!Indoors()){
       if(Click&&OnGuide){Panel(Fly,PC,0);Fly.Go(Spots[Dest].Shot);return;}
       if(!Active){
          const int32 Level=FindLevel(Fly.GetActorLocation(),true);
          if(Level<0||FMath::Abs(Floors[Level].Z+1.645-Fly.GetActorLocation().Z*.01)>.10)return;
          Panel(Fly,PC,0);Land(Fly);
       }
       if(!Indoors())return;
    }
    Panel(Fly,PC,0);
    if(Riding>=0){
       Toast=TEXT("到站后可开始步行引导");ToastAge=3.f;return;
    }
    if(Air.Open()){
       if(Air.Validated){
           Air.ContinueTo=Dest;
           if(Air.Seated){Air.Outward=Air.Standing=true;}
           else Air.Plan(Pos,true);
           Toast=TEXT("先沿廊桥返回，再步行至 ")+Spots[Dest].Name;ToastAge=3.f;
           Fly.Info=true;return;
       }
       Air.Clear();
    }
    GuideTo(Dest);
    Fly.Info=true;return;
 }
 if((Click&&Hover>=0)||Key(EKeys::Enter)){
    if(Click)Item=Hover;
    int32 Dest=MenuItems[Item];Panel(Fly,PC,0);Fly.Go(Spots[Dest].Shot);
 }
}
void FWalk::NearbyPortal(AAtlasFly& Fly)
{
 if(Here<0||!Active||Riding>=0)return;
 Nearby=INDEX_NONE;double Score=1.e6;
 const V2 Forward=Facing(Fly.Yaw);
 const FFloor& F=Floors[Here];
 for(auto Ref:F.Doors){
    const auto& D=Doors[Ref];V2 To=D.P-Pos;const double Gap=To.Size();
    if(Gap>D.Radius)continue;
    if(Gap>.48){
        V2 Trial=Pos;F.Advance(Trial,To);
        if(!Trial.Equals(D.P,.036))continue;
    }
    const double Fit=Gap-.338*(Forward|Facing(D.Yaw))-(Ref==Guide.Leg?.58:0.);
    if(Fit<Score){Score=Fit;Nearby=Ref;}
 }
 Header=F.Describe(Pos);
}
void FWalk::ShuttleJourney(AAtlasFly& Fly,bool East,bool International,bool AtStairs,bool Through)
{
 const FString End=International?TEXT("I"):TEXT("");
 const FString Origin=AtStairs?FString(East?TEXT("APMT2"):TEXT("APMT1"))+End:FString(East?TEXT("EastStart"):TEXT("Start"));
 const FString Arrival=FString(East?TEXT("APMS2"):TEXT("APMS1"))+(International?TEXT("G"):TEXT("H"));
 const FString Target=Through?(East?(International?TEXT("S2_G171"):TEXT("S2_H183")):
                               (International?TEXT("S1_G119"):TEXT("S1_H105"))):Arrival;
 const auto Find=[&](const FString& Key){return Spots.IndexOfByPredicate([&](const FDestination& S){return S.Key==Key;});};
 int32 A=Find(Origin),B=Find(Target);
 if(A<0||B<0||!Guide.Ready)return;
 Fly.Go(Spots[A].Shot);
 GuideTo(B,true);
 if(Guide.Target<0)return;
 Guide.Following=true;Guide.Level=INDEX_NONE;Invite=0.;
 Toast=FString(East?TEXT("东线    T2 → S2"):TEXT("西线    T1 → S1"))+(International?TEXT("    国际及地区"):TEXT("    国内"))+TEXT("    ·    T 切换手动");
 if(Through){
    Guide.ConnectFlight=Air.Paths.IndexOfByPredicate([B](const auto& P){return P.Destination==B;});
    if(Air.Paths.IsValidIndex(Guide.ConnectFlight)){
       const auto& Flight=Air.Paths[Guide.ConnectFlight];
       Toast=FString(East?TEXT("T2  →  S2    "):TEXT("T1  →  S1    "))+Flight.Key+TEXT(" 登机口   →   ")+Flight.Flight+TEXT("   6A");
    }
 }
 ToastAge=4.4f;
 UE_LOG(LogTemp,Display,TEXT("PVG_SHUTTLE_JOURNEY %s -> %s"),*Origin,*Target);
}
void FWalk::Board(AAtlasFly& Fly,int32 Ref)
{
 if(!Doors.IsValidIndex(Ref))return;
 auto& D=Doors[Ref];Shuttle.Reset();Riding=Ref;Travel=0.;Fade=0.;
 BeginRide=Pos;RideYaw=Fly.Yaw;RidePitch=Fly.Pitch;TurnOffset=GlidePitch=0.;
 Drift=V2::ZeroVector;Speed=0.;OnBelt=false;
 Nearby=INDEX_NONE;Header=D.Name;
 Sample(TEXT("bell"),.347f);
 UE_LOG(LogTemp,Display,TEXT("PVG_BOARD %s->%s %s"),*Floors[D.From].Id,*Floors[D.To].Id,*D.Kind);
}
void FWalk::TravelStep(AAtlasFly& Fly,float Dt,float MouseX,float MouseY)
{
 const auto& D=Doors[Riding];
 const double Prior=Travel;
 Travel=FMath::Min(Travel+Dt,D.Duration);
 double T=FMath::Clamp(Travel/D.Duration,0.,1.);
 const bool Stairs=D.Kind==TEXT("stairs");
 const bool Train=D.Kind==TEXT("train");
 const bool Ride=Train||D.Kind==TEXT("cabin");
 const double Z0=Floors[D.From].Z,Z1=Floors[D.To].Z;
 TurnOffset=FMath::UnwindDegrees(TurnOffset+MouseX*.113);
 GlidePitch=FMath::Clamp(GlidePitch+MouseY*.113,-62.,62.);
 const double Lock=Hermite(Travel/.647);
 const double Ease=Hermite((Travel-.54)/.362);
 Fly.Yaw=RideYaw+FMath::UnwindDegrees(D.Yaw-RideYaw)*Lock+TurnOffset;
 Fly.Pitch=FMath::Lerp(RidePitch,Stairs?-6.5:0.,Lock)+GlidePitch;
 double Alt=Z0;
 if(Stairs){
   // First align with the chosen entrance. The rise starts only after the flat comb plate.
   const double Path=FMath::Max(.001,(D.Q-D.P).Size());
   const double Progress=FMath::Clamp((Travel-.547)/(D.Duration-.547),0.,1.);
   double Dist=Path*Progress;
   Pos=FMath::Lerp(BeginRide,D.P,Lock)+(D.Q-D.P)*Progress;
   double Rise=FMath::Clamp((Dist-D.Lead)/FMath::Max(.39,D.Run),0.,1.);
   Alt=FMath::Lerp(Z0,Z1,Rise)+.091*Ease*Hermite((D.Duration-Travel)/.44);
   Here=Rise>.5?D.To:D.From;
   if(D.Extra.StartsWith(TEXT("APM"))){
      const double Slope=Hermite((Dist-.79)/3.32)*Hermite((Path-Dist-.423)/4.17);
      Fly.Pitch=FMath::Lerp(RidePitch,-5.+(Z1<Z0?-19.:18.)*Slope,Lock)+GlidePitch;
   }
 }else if(Train){
   // The same train, window sight lines and seated riders span the entire journey.
   // Translation uses Unreal centimetres (north, east, up); Pos is in site metres.
   Shuttle.Animate(Fly,*this,D,Travel);
   const FVector Offset=Shuttle.Translation*.01;
   const double Motor=Shuttle.Motor;
   const double Sway=(FMath::Sin(Travel*1.72)*.017+FMath::Sin(Travel*3.18)*.005)*Motor;
   Pos=FMath::Lerp(BeginRide,D.P,Lock)+V2(Offset.Y+Sway,Offset.X);
   Alt=Z0+Offset.Z+.004*Motor*FMath::Sin(Travel*5.49);
   Here=Shuttle.Progress>.5?D.To:D.From;
   Fade=0.;
   const double Pan=FMath::UnwindDegrees(D.Run*90.-D.Yaw)*.439*Hermite((Travel-2.18)/4.9)*Hermite((D.Duration-Travel-4.784)/4.6);
   const double Exit=FMath::UnwindDegrees(-D.Run*90.-D.Yaw)*Hermite((Travel-D.Duration+4.663)/3.671);
   if(!Shuttle.FreeLook&&(FMath::Abs(MouseX)+FMath::Abs(MouseY)>.05)){
      Shuttle.FreeLook=true;TurnOffset+=Pan+Exit;
   }
   if(!Shuttle.FreeLook)Fly.Yaw+=Pan+Exit;
   if(Prior<D.Duration-2.159&&Travel>=D.Duration-2.159)Sample(TEXT("bell"),.374f);
 }else{
   double Cut=Ride?.817:.5;
   const double Span=Ride?.087:.257;
   Fade=Hermite((T-Cut+Span)/Span)*(1.-Hermite((T-Cut)/Span));
   if(T<Cut){
     Pos=FMath::Lerp(BeginRide,D.P,Lock);
     if(!Ride)Pos+=Facing(D.Yaw)*.43*Lock;
   }else{
     Here=D.To;Pos=D.Q;Alt=Z1;
     Fly.Yaw=D.Exit+TurnOffset;
     if(!Ride)Pos-=Facing(D.Exit)*.327*(1.-Hermite((T-Cut)/(1.-Cut)));
   }
 }
 Fly.Pitch=FMath::Clamp(Fly.Pitch,-82.,82.);
 Fly.SetActorLocationAndRotation(EyeAt(Pos,Alt+1.645),FRotator(Fly.Pitch,Fly.Yaw,0.));
 if(T<1.)return;
 Shuttle.Reset();Riding=INDEX_NONE;Fade=Travel=0.;Here=D.To;Pos=D.Q;
 Height=FootHeight=1.645;Fly.Place=Floors[Here].Title;Header=Fly.Place;Invite=0.;
 Toast=Fly.Place;ToastAge=2.1f;
 if(!Stairs)Sample(TEXT("bell"),.53f);
 NearbyPortal(Fly);
}

V2 FWalk::Conveyor()const
{
 for(int32 Ref:Floors[Here].Tracks){
    const auto& B=Tracks[Ref];const auto Axis=B.B-B.A;double Length=Axis.Size();
    if(Length<.01)continue;
    V2 U=Axis/Length;double Dot=(Pos-B.A)|U;
    if(Dot<.04||Dot>=Length-.07)continue;
    if(FMath::Abs((Pos-B.A)^U)>B.Width*.5)continue;
    return U*B.Speed;
 }
 return V2::ZeroVector;
}
void FWalk::Jump()
{
 if(Airborne||Riding>=0||Seat>=0)return;
 Airborne=true;JumpTime=JumpHeight=0.;
 if(Outside()){
    Body.Velocity=3.82;Body.LaunchZ=Body.Z;Body.Jumping=true;
    LaunchBelt=V2::ZeroVector;
 }else LaunchBelt=Conveyor();
 Nearby=Chair=INDEX_NONE;OnBelt=false;
}
void FWalk::Footstep(AAtlasFly& Fly,V2 Request,float Dt,bool Sprint)
{
 if(Outside()){GroundStep(Fly,Request,Dt,Sprint);return;}
 auto& F=Floors[Here];
 const double Pace=Request.Size();
 Drift=FMath::Vector2DInterpTo(Drift,Request,Dt,Airborne?4.9f:Request.IsNearlyZero()?18.746f:12.0f);
 const V2 Belt=Airborne?LaunchBelt:Conveyor();
 OnBelt=!Airborne&&!Belt.IsNearlyZero();
 V2 Old=Pos;
 const V2 Delta=(Drift+Belt)*double(Dt);
 if(!Delta.IsNearlyZero(.000001)){
    if(ExitAtDoor(Fly,Delta)){GroundStep(Fly,Request,Dt,Sprint);return;}
    F.Advance(Pos,Delta);
 }
 const double Net=(Pos-Old-Belt*double(Dt)).Size();
 Speed=Net/FMath::Max(.002f,Dt);
 double Gain=0.;
 if(Airborne){
    // Analytical arc in metres. Keep the takeoff velocity of a moving walkway.
    JumpTime+=Dt;
    JumpHeight=JumpTime*(3.82-4.905*JumpTime);
    if(JumpHeight<=0.){
       Airborne=false;JumpHeight=JumpTime=0.;
       OnBelt=!Conveyor().IsNearlyZero();Raised=OnBelt?.06:0.;
       ++FootNo;LastFoot=Stride;
       Sample(OnBelt||!StepStone?TEXT("step_rubber"):TEXT("step_stone"),.354f);
    }
 }else{
    Stride+=Net/FMath::Max(Sprint?1.031:.739,Speed/(Sprint?3.76:2.94));
    if(Stride-LastFoot>=1.){
       LastFoot=Stride;
       ++FootNo;Sample(OnBelt||!StepStone?TEXT("step_rubber"):TEXT("step_stone"),Sprint?.296f:.184f);
    }
    if(Fly.Prefs.V[AtlasPrefs::Bob])Gain=FMath::Clamp(FMath::Min(Speed,Pace+.1)/1.542,0.,1.);
    Raised=FMath::FInterpTo(Raised,OnBelt?.06:0.,Dt,12.);
 }
 FootHeight=Height+Raised+JumpHeight+FMath::Sin(Stride*2.*PI)*(.017+(Sprint?.01:0.))*Gain;
 const double Roll=FMath::Sin(Stride*PI)*Gain*.116;
 Fly.SetActorLocationAndRotation(EyeAt(Pos,F.Z+FootHeight),FRotator(Fly.Pitch,Fly.Yaw,Roll));
}
bool FWalk::Input(AAtlasFly& Fly,APlayerController* PC,float Dt)
{
 auto Hit=[PC](const FKey& K){return PC->WasInputKeyJustPressed(K);};
 auto Held=[PC](const FKey& K){return PC->IsInputKeyDown(K);};
 if(Hit(EKeys::Home)){Fly.Go(0);return true;}
 if(Hit(EKeys::L))Fly.Grade((Fly.LightMode+1)%3);
 if(Hit(EKeys::F)){Fly.SetOption(AtlasPrefs::Detail,Fly.Performance?1:0);Toast=Fly.Performance?TEXT("流畅模式"):TEXT("高画质模式");ToastAge=1.86f;}
 if(Hit(EKeys::P)){Fly.SetOption(AtlasPrefs::Announcement,QuietPA?1:0);Toast=QuietPA?TEXT("广播已关闭"):TEXT("广播已开启");ToastAge=1.92f;}
 if(Hit(EKeys::J)){Fly.SetOption(AtlasPrefs::Mute,Muted?0:1);Toast=Muted?TEXT("环境音已关闭"):TEXT("环境音已开启");ToastAge=1.86f;}
 if(Hit(EKeys::H)){Fly.Info=true;Help=!Help;Invite=0.;}
 if(Hit(EKeys::N)&&Guide.Target>=0){if(Guide.Following){Drift=V2::ZeroVector;Speed=0.;}Guide.Reset();Toast=TEXT("已结束引导");ToastAge=1.68f;}
 if(Hit(EKeys::F8)){Fly.SetOption(AtlasPrefs::Hud,!Fly.Info);Help=false;Invite=0.;}
 if(Hit(EKeys::F9)){Fly.HideFrames=2;FScreenshotRequest::RequestScreenshot(false);}
 Invite=FMath::Max(0.,Invite-Dt);ToastAge=FMath::Max(0.f,ToastAge-Dt);
 float Dx=0,Dy=0;Fly.LookInput(PC,Dx,Dy);
 Dt=FMath::Min(.094f,Dt);
 if(OnBoard(Fly,PC,Dt,Dx,Dy))return true;
 const bool Steering=Held(EKeys::W)||Held(EKeys::A)||Held(EKeys::S)||Held(EKeys::D)||
    Held(EKeys::Left)||Held(EKeys::Right)||Held(EKeys::Up)||Held(EKeys::Down);
 if(Guide.Following&&(Steering||Hit(EKeys::SpaceBar)||Hit(EKeys::T)||Hit(EKeys::E)||Hit(EKeys::Enter))){
    Guide.StopFollow();Drift=V2::ZeroVector;Speed=0.;
    Toast=TEXT("已切回手动行走");ToastAge=1.36f;
 }else if(!Airborne&&Guide.Target>=0&&Seat<0&&Hit(EKeys::T)){
    Guide.Following=true;Guide.Level=INDEX_NONE;Invite=ToastAge=0.;
    Drift=V2::ZeroVector;Speed=0.;
 }
 if(Riding>=0){
    const auto& Ride=Doors[Riding];
    Shuttle.Fast=(Ride.Kind==TEXT("train")||Ride.Extra.StartsWith(TEXT("APM")))&&(Held(EKeys::LeftShift)||Held(EKeys::RightShift));
    TravelStep(Fly,Dt*(Shuttle.Fast?4.f:1.f),Dx,Dy);return true;
 }
 if(!Airborne&&Nearby>=0&&(Hit(EKeys::E)||Hit(EKeys::Enter))){Board(Fly,Nearby);return true;}
 if(Hit(EKeys::R)){if(Outside())ResetOutside(Fly);else Fly.Go(Fly.Shot);return true;}
 for(int32 K=0;K<10;++K)if(Hit(NumberKeys[K])){Fly.Go(Quick[K]);return true;}
 if(Hit(EKeys::Tab)){
    if(!Pages[0].IsEmpty()){
        int N=Pages[0].Num(),I=Pages[0].IndexOfByKey(Current);
        I=(I+(Held(EKeys::LeftShift)?N-1:1))%N;
        Fly.Go(Spots[Pages[0][I]].Shot);
    }
    return true;
 }
 if(Indoors()&&!Airborne&&Sit(Fly,PC,Dt,Dx,Dy))return true;
 if(Hit(EKeys::SpaceBar))Jump();
 Body.FastDrop=Outside()&&Airborne&&!Body.Jumping&&Held(EKeys::Q);
 float Wish=Held(EKeys::RightMouseButton)?47.f:Fly.Prefs.BaseFov(Outside()?84.f:Spots[Current].Fov);
 Fly.Optics->SetFieldOfView(FMath::FInterpTo(Fly.Optics->FieldOfView,Wish,Dt,11.81f));
 if(Guide.Following){
    FollowStep(Fly,Dt,Dx,Dy,Held(EKeys::LeftShift)||Held(EKeys::RightShift),Held(EKeys::LeftControl));
    return true;
 }
 double Gain=.115*(Fly.Optics->FieldOfView/84.f);
 Fly.Yaw=FMath::UnwindDegrees(Fly.Yaw+Dx*Gain+(Held(EKeys::Right)-Held(EKeys::Left))*82.f*Dt);
 Fly.Pitch=FMath::Clamp(Fly.Pitch+Dy*Gain+(Held(EKeys::Up)-Held(EKeys::Down))*53.f*Dt,-85.,85.);
 const bool Sprint=Held(EKeys::LeftShift)||Held(EKeys::RightShift);
 const auto Forward=Facing(Fly.Yaw);
 const auto Right=V2(Forward.Y,-Forward.X);
 const double Speed0=Fly.Prefs.GroundSpeed(Sprint,Held(EKeys::LeftControl)||Held(EKeys::RightControl));
 V2 Req=Forward*double(Held(EKeys::W)-Held(EKeys::S))+Right*double(Held(EKeys::D)-Held(EKeys::A));
 if(!Req.IsNearlyZero())Req.Normalize();
 if(!Airborne&&!Req.IsNearlyZero()&&Nearby>=0){
    const auto& D=Doors[Nearby];
    if(D.Kind==TEXT("stairs")&&(Pos-D.P).Size()<.889&&(Req|Facing(D.Yaw))>.686){
        Board(Fly,Nearby);return true;
    }
 }
 Footstep(Fly,Req*Speed0,Dt,Sprint);
 return true;
}
}

