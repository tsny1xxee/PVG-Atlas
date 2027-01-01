#include "AtlasFly.h"
#include "Passenger.h"
#include "Components/StaticMeshComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "GameFramework/PlayerController.h"
#include "InputKeyEventArgs.h"
#include "InputCoreTypes.h"
#include "UnrealClient.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"

// The same gates, speed controls and transition rules as the interactive game.
bool AAtlasFly::TestAir(APlayerController* PC)
{
 using namespace Passenger;
 const int32 F=++TestFrame;
 auto End=[&](){
    UE_LOG(LogTemp,Display,TEXT("PVG_BOARD_DONE failures=%d frames=%d runs=%d samples=%d"),TestErrors,F,WalkGoal,WalkShots);
    BoardTest=false;FPlatformMisc::RequestExit(false);return true;
 };
 if(!Walk||F>9600){++TestErrors;return End();}
 auto& W=*Walk;
 auto& A=W.Air;
 if(F==1){
    WalkGoal=WalkShots=WalkPause=WalkPhase=0;
    if(A.Paths.Num()!=143||!A.Reader.IsValid()||!A.People.IsValid()||A.Covers.Num()<6||!A.Guests[0].Mesh.IsValid()||!A.Guests[1].Mesh.IsValid()){++TestErrors;return End();}
 }
 // Timed capture of the actual walk. Preserve the complete continuous
 // route, slowing at the reader, the greeting and both seat transitions.
 if(FParse::Param(FCommandLine::Get(),TEXT("AtlasBoardFilm"))){
    auto Fail=[&](const TCHAR* Name){
       UE_LOG(LogTemp,Display,TEXT("PVG_BOARD_FILM_FAIL %s"),Name);++TestErrors;return End();
    };
    if(WalkOut.IsEmpty())return Fail(TEXT("directory"));
    const bool Through=FParse::Param(FCommandLine::Get(),TEXT("AtlasThroughFilm"));
    if(F==1){
       if(Through){
          W.ShuttleJourney(*this,false,false,false,true);
          WalkGoal=W.Guide.ConnectFlight;WalkPhase=-1;WalkCorner=WalkDoor=0;
          if(!W.Guide.Following||!A.Paths.IsValidIndex(WalkGoal)||A.Paths[WalkGoal].Key!=TEXT("H105"))
             return Fail(TEXT("T1-S1"));
       }else{
          W.QuickFlight(*this,true);
          if(!A.Nearby())return Fail(TEXT("gate"));
          WalkGoal=A.Near;
       }
       Info=true;
       W.Lights(*this,.02f,true);
    }
    if(F<38||FScreenshotRequest::IsScreenshotRequested())return true;
    int32 Step=1;FParse::Value(FCommandLine::Get(),TEXT("AtlasBoardStride="),Step);
    Step=FMath::Clamp(Step,1,60);
    constexpr double Frame=1./30.;
    auto Smooth=[](double X){X=FMath::Clamp(X,0.,1.);return X*X*(3.-2.*X);};
    const auto& Flight=A.Paths[WalkGoal];
    // Even a sampling run records the encounter at 30 fps so that the
    // nod and the traveller turning into the aisle can be viewed in real time.
    if(A.Open()&&WalkPhase==1&&V2::Distance(W.Pos,Flight.Greeter)<4.48&&A.WelcomeTime<3.331)Step=1;
    for(int32 K=0;K<Step;++K){
       // Capture Ctrl+F4 in one take, from the entrance to the window.
       // The controller owns the actual doors, travel, check-in and boarding.
       if(WalkPhase<0){
          W.ToastAge=FMath::Max(0.f,W.ToastAge-float(Frame));
          if(++WalkPause<36)continue;
          if(W.Riding>=0){
             const auto& Ride=W.Doors[W.Riding];
             const bool Rail=Ride.Kind==TEXT("train");
             const double Left=FMath::Min(double(W.Travel),double(Ride.Duration-W.Travel));
             const double Gain=1.+(Rail?3.:1.15)*Smooth((Left-(Rail?2.75:1.1))/(Rail?4.2:1.5));
             if(!Rail)W.Shuttle.StepFlights(GetActorLocation(),Frame*(Gain-1.),W.Riding);
             for(int32 I=0;I<6&&W.Riding>=0;++I)W.TravelStep(*this,float(Frame*Gain/6.));
             if(W.Riding<0){
                if(W.Here!=Ride.To||!W.Pos.Equals(Ride.Q,.003))return Fail(TEXT("transfer-end"));
                if(Rail)++WalkDoor;
                else if(Ride.Extra.StartsWith(TEXT("APM")))++WalkCorner;
                UE_LOG(LogTemp,Display,TEXT("PVG_THROUGH frame=%d arrived=%s stairs=%d trains=%d"),
                   WalkShots,*W.Floors[W.Here].Id,WalkCorner,WalkDoor);
             }
          }else{
             if(W.Guide.Target<0||!W.Guide.Following)return Fail(TEXT("transfer-route"));
             if(W.Guide.Pending||W.Guide.Level!=W.Here)W.GuideStep(true);
             const double Gain=1.+.94*Smooth((W.Guide.Distance-2.)/6.)*Smooth((W.Guide.Pace-1.7)/3.);
             for(int32 I=0;I<4&&W.Riding<0&&W.Guide.Target>=0&&!A.Open();++I)
                W.FollowStep(*this,float(Frame*Gain/4.),0.,0.,true,false);
          }
          if(A.Open()){
             if(A.Active!=WalkGoal||WalkDoor!=1||WalkCorner!=2)return Fail(TEXT("transfer-gate"));
             UE_LOG(LogTemp,Display,TEXT("PVG_THROUGH frame=%d gate=%s"),WalkShots,*Flight.Key);
             WalkPhase=1;WalkPause=0;
          }
          continue;
       }
       if(WalkPhase==0){
          if(++WalkPause<45)continue;
          if(!W.StartBoarding(*this,WalkGoal,true))return Fail(TEXT("scan"));
          WalkPhase=1;WalkPause=0;
       }
       if(!A.Open())return Fail(TEXT("route"));
       if(WalkPhase==2||WalkPhase==5){
          ++WalkPause;
          const double Sign=WalkPhase==2?-1.:1.;
          Yaw=Flight.Heading+Sign*(72.+17.*Smooth(WalkPause/52.));
          Pitch=-9.1-6.12*Smooth(WalkPause/53.);
          W.BoardView(*this,Frame);
          if(Through&&WalkPhase==2&&WalkPause>=106){
             if(!A.Seated||A.Row!=5||A.Seat!=0||A.Active!=WalkGoal)return Fail(TEXT("transfer-seat"));
             UE_LOG(LogTemp,Display,TEXT("PVG_THROUGH frame=%d seat=6A gate=%s"),WalkShots,*Flight.Key);
             UE_LOG(LogTemp,Display,TEXT("PVG_BOARD_FILM_DONE frames=%d faults=%d"),WalkShots,TestErrors);
             return End();
          }
          if(!Through&&WalkPause==83&&WalkPhase==2){
             W.Map=true;A.SeatChart=true;A.MarkGoal();
             WalkPause=0;WalkPhase=3;
          }else if(WalkPause>=104&&WalkPhase==5){
             if(!A.Seated||A.Row!=5||A.Seat!=Flight.Rows[5].X.Num()-1)return Fail(TEXT("window"));
             UE_LOG(LogTemp,Display,TEXT("PVG_BOARD_FILM_DONE frames=%d faults=%d"),WalkShots,TestErrors);
             return End();
          }
          continue;
       }
       if(WalkPhase==3){
          if(++WalkPause==32)A.MarkSeat=Flight.Rows[5].X.Num()-1;
          if(WalkPause>=76){
             W.Map=A.SeatChart=false;
             A.GoalRow=A.MarkRow;A.GoalSeat=A.MarkSeat;A.Inward=A.Standing=true;
             WalkPause=0;WalkPhase=4;
          }
          continue;
       }
       const double Range=V2::Distance(W.Pos,Flight.Greeter);
       const int32 Stage=Flight.Stage(A.Hit);
       double Gain=A.Validated?(Stage<=2?1.91:Stage==3?1.:1.42):1.;
       if(Range<4.&&WalkPhase==1)Gain=.81;
       if(WalkPhase==4)Gain=2.15;
       if(A.Seated)Gain=1.;
       if(K>0)A.StepGuests(W.Pos,Frame);
       for(int32 I=0;I<5;++I)W.BoardTick(*this,Frame*Gain/5.,V2::ZeroVector,0.,false);
       if(A.Seated&&A.Rest>=1.&&!A.Standing){
          if(WalkPhase==1){
             if(A.Row!=5||A.Seat!=0||A.WelcomeTime<0.)return Fail(TEXT("arrival"));
             WalkPhase=2;
          }else WalkPhase=5;
          WalkPause=0;
       }
    }
    if(WalkShots%10==0)UE_LOG(LogTemp,Display,TEXT("PVG_BOARD_FILM frame=%d phase=%d lane=%d state=%d gaze=%.2f bow=%.3f turn=%.3f"),
                WalkShots,WalkPhase,A.Hit.Lane,Flight.Stage(A.Hit),Yaw,A.Bend,A.Turn);
    FScreenshotRequest::RequestScreenshot(WalkOut/FString::Printf(TEXT("board_%05d.png"),WalkShots++),true,false);
    return true;
 }
 // Exercise live input dispatch through player-controller events. Only long
 // straight walks are advanced faster, one normal movement step at a time.
 if(F<=203){
    auto Key=[&](int32 At,const FKey& K,int32 Hold=2){
       if(F==At||F==At+Hold)PC->InputKey(FInputKeyEventArgs::CreateSimulated(K,F==At?IE_Pressed:IE_Released,F==At?1.f:0.f));
    };
    auto Check=[&](bool OK,const TCHAR* Label){
       if(!OK)++TestErrors;
       UE_LOG(LogTemp,Display,TEXT("PVG_BOARD_KEY %s %s"),Label,OK?TEXT("PASS"):TEXT("FAIL"));
    };
    auto Photo=[&](FString Label){
       if(!WalkOut.IsEmpty()&&!FScreenshotRequest::IsScreenshotRequested()){
          W.Lights(*this,.033f,true);
          FScreenshotRequest::RequestScreenshot(WalkOut/(Label+TEXT(".png")),true,false);
       }
    };
    auto Advance=[&](){
       for(int32 I=0;I<4200&&A.Open()&&(!A.Seated||A.Rest<1.||A.Standing)&&
                      (A.Auto()||A.Seated||!A.Validated);++I)
           W.BoardTick(*this,.034,V2::ZeroVector,0.,true);
    };
    Key(12,EKeys::LeftShift,4);Key(13,EKeys::F10);
    if(F==18){
       Check(A.Nearby()&&A.Paths[A.Near].Key==TEXT("10")&&!A.Open(),TEXT("shift-f10-at-gate"));
       Photo(TEXT("01_gate"));
    }
    Key(19,EKeys::E);
    if(F==24){
       Check(A.Open()&&!A.Auto()&&!A.Validated,TEXT("e-reader"));
       Advance();
       Check(A.Open()&&A.Validated&&A.Slide>.99,TEXT("reader-open"));
       Photo(TEXT("02_scan"));
    }
    Key(27,EKeys::C);
    if(F==32){
       Check(W.Map&&A.SeatChart&&A.Open()&&A.MarkRow==5,TEXT("c-seat-chart"));
       Photo(TEXT("03_cabin_map"));
    }
    Key(34,EKeys::C);Key(39,EKeys::W,16);Key(42,EKeys::SpaceBar);
    if(F==51){
       Check(A.Open()&&!W.Map&&A.Miles>.2&&A.Pace>.1,TEXT("manual-w"));
       Check(A.Jump>0.,TEXT("space-jump"));
    }
    Key(58,EKeys::T);
    if(F==63){
       Check(A.Inward,TEXT("t-resume"));
       Advance();Check(A.Seated&&A.Row==5&&A.Seat==0,TEXT("seat-arrival"));
       Photo(TEXT("04_seated"));
    }
    Key(66,EKeys::V);
    if(F==70)Check(!W.Active&&!A.Open()&&A.Shown>=0,TEXT("v-flight"));
    Key(72,EKeys::V);
    if(F==76)Check(A.Open()&&A.Seated&&A.Row==5&&A.Seat==0,TEXT("v-seat-recovery"));
    Key(79,EKeys::C);Key(83,EKeys::Right);Key(87,EKeys::Down);
    if(F==91)Check(W.Map&&A.MarkSeat==1&&A.MarkRow==6,TEXT("seat-keys"));
    Key(92,EKeys::PageDown);
    if(F==96){Check(A.TopRow>0&&A.MarkRow>10,TEXT("chart-pages"));Photo(TEXT("05_chart_rear"));}
    Key(97,EKeys::Enter);
    if(F==101){
       Advance();
       Check(!W.Map&&A.Open()&&A.Seated&&A.Row==A.MarkRow&&A.Seat==A.MarkSeat,TEXT("walk-selected-seat"));
    }
    Key(103,EKeys::E);
    if(F==107){
       Check(A.Seated&&A.Standing,TEXT("e-stand"));
       Advance();
       if(A.Open()){
          const auto& D=A.Paths[A.Active];
          W.Pos=D.At(D.Aisles[0],D.Rows[5].S);A.Hit=D.Project(W.Pos);A.Z=D.Sill;
          W.BoardTick(*this,.041,V2::ZeroVector,0.,false);
          Check(A.AtRow==5&&A.Choices.Num()>1,TEXT("manual-row"));
       }
    }
    Key(110,EKeys::Q);Key(114,EKeys::E);
    if(F==118){
       Advance();
       Check(A.Seated&&A.Seat==1&&A.Row==5,TEXT("q-change-seat"));
    }
    Key(119,EKeys::X);
    if(F==123){Check(A.Outward,TEXT("x-return"));Advance();Check(!A.Open()&&A.Shown<0,TEXT("x-terminal"));}
    Key(125,EKeys::F10);
    if(F==130){
       Check(A.Open()&&A.Inward&&A.Paths[A.Active].Key==TEXT("C75"),TEXT("f10-next-automatic"));
       Advance();
    }
    Key(132,EKeys::F3);Key(135,EKeys::B);Key(138,EKeys::O);Key(141,EKeys::A);Key(144,EKeys::R);Key(147,EKeys::D);
    if(F==151){
       Check(W.Menu&&W.Finding&&W.Query==TEXT("BOARD")&&W.MenuItems.Num()==143,TEXT("search-all-flights"));
       Photo(TEXT("06_directory"));
       W.UseQuery(TEXT("MU1001"));
       Check(W.MenuItems.Num()==1&&W.Spots[W.MenuItems[0]].Key==TEXT("T1_1"),TEXT("search-by-flight"));
       W.UseQuery(TEXT("A350"));
       Check(W.MenuItems.Num()>=10,TEXT("search-by-aircraft"));
       W.UseQuery(TEXT("H105"));
    }
    Key(153,EKeys::SpaceBar);
    if(F==158){
       Check(A.Outward&&A.ContinueTo>=0,TEXT("return-before-guide"));
       Advance();
       Check(!A.Open()&&W.Spots.IsValidIndex(W.Guide.Target)&&W.Spots[W.Guide.Target].Key==TEXT("S1_H105"),TEXT("resume-terminal-guide"));
    }
    if(F==160){
       const int K=A.Paths.IndexOfByPredicate([](const auto& P){return P.Key==TEXT("H107");});
       if(K>=0)Go(W.Spots[A.Paths[K].Destination].Shot);
    }
    Key(164,EKeys::Q);
    if(F==168)Check(A.HasChoice&&A.Nearby()&&A.Paths[A.Near].Key==TEXT("H108"),TEXT("dual-reader-q"));
    Key(169,EKeys::T);
    if(F==173){
       Check(A.Open()&&A.Paths[A.Active].Key==TEXT("H108"),TEXT("dual-reader-branch"));
       Advance();
       Check(A.Open()&&A.Seated,TEXT("dual-reader-6a"));
    }
    Key(175,EKeys::M);
    if(F==180){
       bool Fits=W.Map&&!A.SeatChart&&A.Open();
       if(Fits)for(const auto& L:A.Paths[A.Active].Lanes)for(auto P:{L.A.P,L.B.P}){
          const auto Delta=(P-W.MapFocus)*(3.17*W.Zoom);
          Fits=Fits&&FMath::Abs(Delta.X)<594.&&FMath::Abs(Delta.Y)<276.;
       }
       Check(Fits,TEXT("m-map"));
       Photo(TEXT("07_bridge_map"));
    }
    Key(181,EKeys::M);Key(184,EKeys::E);
    if(F==188)Advance();
    Key(189,EKeys::V);Key(193,EKeys::V);
    if(F==197)Check(A.Open()&&A.Validated&&!A.Seated,TEXT("v-aisle"));
    Key(198,EKeys::R);
    if(F==203)Check(!A.Open()&&W.Indoors()&&A.Nearby(),TEXT("r-gate"));
    return false;
 }

 // Preserve the original four station tours and check their Ctrl variants
 // as end-to-end journeys. Use real keys and the normal walk and train code.
 if(F>=204&&F<244){
    const int32 Trip=(F-204)/10,At=(F-204)%10;
    static const FKey Functions[]={EKeys::F4,EKeys::F5,EKeys::F6,EKeys::F7};
    static const TCHAR* Gates[]={TEXT("H105"),TEXT("H183"),TEXT("G119"),TEXT("G171")};
    auto Send=[&](FKey Key,bool Down){
       PC->InputKey(FInputKeyEventArgs::CreateSimulated(Key,Down?IE_Pressed:IE_Released,Down?1.f:0.f));
    };
    if(At==0)Send(EKeys::LeftControl,true);
    if(At==1)Send(Functions[Trip],true);
    if(At==3){Send(EKeys::LeftControl,false);Send(Functions[Trip],false);}
    if(At!=6)return false;
    const int32 Flight=W.Guide.ConnectFlight;
    bool Pass=A.Paths.IsValidIndex(Flight)&&A.Paths[Flight].Key==Gates[Trip]&&W.Guide.Following;
    int32 Rail=0,Stairs=0,Count=0;
    double Foot=0.,RailMetres=0.;
    constexpr float Dt=.054f;
    while(Pass&&++Count<23500&&!A.Open()){
       if(W.Riding>=0){
          const auto& Ride=W.Doors[W.Riding];
          W.TravelStep(*this,Dt);
          if(W.Riding<0){
             Pass=W.Here==Ride.To&&W.Pos.Equals(Ride.Q,.003);
             if(Ride.Kind==TEXT("train")){++Rail;RailMetres+=V2::Distance(Ride.P,Ride.Q);}
             if(Ride.Extra.StartsWith(TEXT("APM")))++Stairs;
          }
       }else if(W.Guide.Following&&W.Guide.Target>=0){
          const auto Prior=W.Pos;
          W.FollowStep(*this,Dt,0.,0.,true,false);
          const double Moved=V2::Distance(Prior,W.Pos);
          Foot+=Moved;
          if(Moved>Dt*Prefs.GroundSpeed(true,false)+.001||!W.Floors[W.Here].Contains(W.Pos))Pass=false;
       }else Pass=false;
    }
    Pass=Pass&&Rail==1&&Stairs==2&&A.Open()&&A.Active==Flight;
    for(int32 T=0;Pass&&T<4000&&(!A.Seated||A.Rest<1.);++T){
       W.BoardTick(*this,Dt,V2::ZeroVector,0.,true);
       if(T%4==0)A.StepGuests(W.Pos,Dt*4.);
       if(!A.Open())Pass=false;
    }
    Pass=Pass&&A.Seated&&A.Row==5&&A.Seat==0&&A.WelcomeTime>0.;
    if(!Pass)++TestErrors;
    UE_LOG(LogTemp,Display,TEXT("PVG_BOARD_TRANSFER %s %s walk=%.2f train=%.2f rides=%d stairs=%d steps=%d"),
        Gates[Trip],Pass?TEXT("PASS"):TEXT("FAIL"),Foot,RailMetres,Rail,Stairs,Count);
    return true;
 }
 if(WalkGoal>=A.Paths.Num())return End();
 const auto& D=A.Paths[WalkGoal];
 int32 Fault=0;
 auto Need=[&](bool Ok,const TCHAR* Label){
    if(!Ok){
       ++Fault;++TestErrors;
       UE_LOG(LogTemp,Display,TEXT("PVG_BOARD_FAIL gate=%s check=%s lane=%d route=%d pos=%.4f,%.4f z=%.4f"),
         *D.Key,Label,A.Hit.Lane,A.Route.Num(),W.Pos.X,W.Pos.Y,A.Z);
    }
 };
 Go(W.Spots[D.Destination].Shot);A.Detect(W);
 Need(A.Near==WalkGoal,TEXT("selected_gate"));
 Need(D.Shell.Num()==2,TEXT("geometry"));
 // Each flight must have its own active hull and glass. Upper and lower
 // lounges may reach one stand, but only one of their bridges can be open.
 auto Exclusive=[&](int32 Target){
    for(int32 I=0;I<A.Paths.Num();++I)for(auto& Actor:A.Paths[I].Shell){
       if(!Actor.IsValid()||Actor->IsHidden()==(I==Target))return false;
    }
    return true;
 };
 Need(Exclusive(-1),TEXT("closed-before-scan"));
 Need(W.StartBoarding(*this,WalkGoal,true),TEXT("scan"));
 Need(Exclusive(WalkGoal),TEXT("exclusive-bridge"));
 double Metres=0.,Rise=0.;
 int32 Seen=0;
 auto Run=[&](bool Out){
    int32 Steps=0;
    while(A.Open()&&++Steps<2800&&(!A.Seated||A.Standing||A.Rest<1.)){
        const V2 Old=W.Pos;
        const double Height=A.Z;
        W.BoardTick(*this,.042,V2::ZeroVector,0.,true);
        if(A.Open()&&Steps%6==0)A.StepGuests(W.Pos,.252);
        ++WalkShots;
        const double Dist=(W.Pos-Old).Size();
        Metres+=Dist;
        if(Dist>.282){Need(false,TEXT("position_jump"));break;}
        if(!A.Open())break;
        Rise+=FMath::Abs(A.Z-Height);
        if(FMath::Abs(A.Z-Height)>.154){Need(false,TEXT("height_jump"));break;}
        if(A.Validated){
           if(D.Project(W.Pos).Error>.005){Need(false,TEXT("walk_space"));break;}
           Seen|=1<<D.Stage(A.Hit);
        }else if(!W.Floors[W.Here].Contains(W.Pos)){Need(false,TEXT("queue_clearance"));break;}
    }
    if(Steps>=2800)Need(false,Out?TEXT("outbound_timeout"):TEXT("inbound_timeout"));
 };
 if(A.Open()){
    Run(false);
    Need(A.Seated&&A.Row==5&&A.Seat==0&&A.Rest>=1.,TEXT("6A"));
    Need(Seen==31,TEXT("stages"));
    Need(A.WelcomeTime>0.,TEXT("greeting"));
    for(auto& Guest:A.Guests){
       Need(Guest.Instance>=0&&Guest.Settle>=.99,TEXT("travellers-seated"));
       Need(!D.Rows[Guest.Row].Available.Contains(Guest.Chair),TEXT("reserved"));
    }
    Need(A.Slide>.999&&A.Validated&&A.Shown==WalkGoal,TEXT("interlock"));
    Need(FMath::Abs(GetActorLocation().Z*.01-D.Sill-1.178)<.003,TEXT("eye"));
    if(A.Seated){
       const auto& First=D.Rows[5];
       const auto Eye=GetActorLocation()*.01;
       Need(V2::Distance(V2(Eye.Y,Eye.X),D.At(First.X[0]*.974,First.S-.116))<.004,TEXT("window"));
       // Prove the right aisle and each intermediate transverse passage,
       // including switching sides at the back and returning from it.
       int32 NR=D.Rows.Num()-1,NJ=D.Rows[NR].X.Num()-1;
       for(const auto& R:D.Rows){
           for(int32 J=0;J<R.X.Num();++J){
              int32 Side=D.BoardingAisle(R.Number-1,J);
              if(!R.Available.Contains(J))Need(Side<0,TEXT("occupied"));
              if(Side>=0)Need(D.SeatClear(R.Number-1,J,D.Aisles[Side]),TEXT("accessible"));
           }
       }
       Need(D.BoardingAisle(NR,NJ)==D.Aisles.Num()-1,TEXT("last-window"));
       A.GoalRow=NR;A.GoalSeat=NJ;A.Standing=A.Inward=true;Run(false);
       Need(A.Open()&&A.Seated&&A.Row==NR&&A.Seat==NJ,TEXT("aft-cross-aisle"));
       if(A.Seated){A.Standing=A.Outward=true;Run(true);}

       Need(!A.Open()&&A.Shown<0&&W.Here==D.Floor&&W.Floors[W.Here].Contains(W.Pos),TEXT("walk_back"));
       Need(Exclusive(-1),TEXT("closed-after-walk-back"));
    }
 }
 // Follow each centre line manually with the same collision projection, then
 // push laterally against a side wall. This is independent of the T navigator.
 W.Enter(*this,W.Spots[D.Destination].Shot);
 if(W.StartBoarding(*this,WalkGoal,false,true)){
    for(int32 I=1;I<=D.Bridge.Num();++I){
       V2 Aim=I==D.Bridge.Num()?D.At(D.Aisles[0],D.Cross[0]):D.Bridge[I].P;
       int32 J=0;
       while(A.Open()&&V2::Distance(W.Pos,Aim)>.001&&++J<1000){
           V2 Delta=Aim-W.Pos;
           W.BoardTick(*this,.053,Delta.GetSafeNormal(),FMath::Min(4.18,Delta.Size()/.053),false);
           ++WalkShots;
       }
       if(!A.Open()||J>=1000){Need(false,TEXT("manual_walk"));break;}
    }
    if(A.Open()){
       int32 K=D.Bridge.Num()-4;
       W.Pos=(D.Bridge[K].P+D.Bridge[K+1].P)*.5;A.Hit=D.Project(W.Pos);A.Z=A.Hit.Z;
       V2 Axis=(D.Bridge[K+1].P-D.Bridge[K].P).GetSafeNormal();
       for(int J=0;J<40;++J)W.BoardTick(*this,.04,V2(Axis.Y,-Axis.X),4.,false);
       Need(A.Hit.Dist>.607&&A.Hit.Dist<1.045&&D.Project(W.Pos).Error<.004,TEXT("side_rail"));
    }
 }
 UE_LOG(LogTemp,Display,TEXT("PVG_BOARD_RUN %s %s %s distance=%.2f vertical=%.2f"),*D.Key,*D.Plane,Fault?TEXT("FAIL"):TEXT("PASS"),Metres,Rise);
 A.Clear();++WalkGoal;
 return true;
}
