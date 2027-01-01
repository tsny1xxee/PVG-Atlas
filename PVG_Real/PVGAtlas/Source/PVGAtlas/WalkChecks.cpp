#include "AtlasFly.h"
#include "Passenger.h"
#include "Camera/CameraComponent.h"
#include "GameFramework/PlayerController.h"
#include "InputKeyEventArgs.h"
#include "InputCoreTypes.h"
#include "UnrealClient.h"

// Opt-in, offscreen test. All input is sent to the local UE player controller.
bool AAtlasFly::TestWalking(APlayerController* PC)
{
 using namespace Passenger;
 int32 Frame=++TestFrame;
 if(Frame>=37&&Frame<77)return false;
 if(Frame>=77)Frame-=40;
 auto Verify=[&](const TCHAR* Name,bool Good){
    if(!Good)++TestErrors;
    UE_LOG(LogTemp,Display,TEXT("PVG_WALK_CHECK %s %s"),Name,Good?TEXT("PASS"):TEXT("FAIL"));
 };
 auto Finish=[&](){
    if(Walk&&!FParse::Param(FCommandLine::Get(),TEXT("NoSound"))){
       UE_LOG(LogTemp,Display,TEXT("PVG_STREAM blocks=%d peak=%d"),Walk->Queues,Walk->Peaks);
       Verify(TEXT("stereo-mix"),Walk->Queues>80&&Walk->Peaks>160&&Walk->Peaks<32766);
    }
    UE_LOG(LogTemp,Display,TEXT("PVG_WALK_DONE failures=%d frames=%d targets=%d metres=%.2f captures=%d"),TestErrors,Frame,WalkGoal,WalkMetres,WalkShots);
    WalkTest=false;FPlatformMisc::RequestExit(false);return true;
 };
 if(!Walk||Frame>15000){Verify(TEXT("watchdog"),false);return Finish();}
 auto& R=*Walk;
 if(FParse::Param(FCommandLine::Get(),TEXT("AtlasStressAudio"))&&Frame>624){
    if(Frame%11==0)R.Sample(TEXT("bell"),.146f);
    if(Frame%24==0)R.Sample(TEXT("pa_gate"),.181f);
    if(Frame%3==0)R.Sample(TEXT("step_stone"),.261f);
    if(Frame%157==0)R.StopNotice();
    if(Frame%186==0)R.Muted=!R.Muted;
 }
 auto Key=[&](const FKey& K,bool Down){
    PC->InputKey(FInputKeyEventArgs::CreateSimulated(K,Down?IE_Pressed:IE_Released,Down?1.f:0.f));
 };
 auto Press=[&](int32 T,const FKey& K,int32 Duration=2){
    if(Frame==T)Key(K,true);if(Frame==T+Duration)Key(K,false);
 };
 auto Snap=[&](FString Label){
    if(WalkOut.IsEmpty()||FScreenshotRequest::IsScreenshotRequested())return;
    FString Filename=WalkOut/FString::Printf(TEXT("%02d_%s.png"),++WalkShots,*Label);
    FScreenshotRequest::RequestScreenshot(Filename,true,false);
 };
 if(Frame<296){
    if(Frame==14){
       Verify(TEXT("start"),Shot==100&&R.Floors.Num()>=18&&R.Guide.Ready&&R.Spots.Num()>800&&R.Doors.Num()>=320&&R.Active);
       if(!FParse::Param(FCommandLine::Get(),TEXT("NoSound")))Verify(TEXT("sound"),R.Sounds.Num()==17&&R.Sounds[TEXT("crowd")].Channels==2);
    }
    Press(16,EKeys::W,21);Press(20,EKeys::LeftShift,17);
    if(Frame==39)Verify(TEXT("walk"),!R.Pos.Equals(R.Start,.245)&&R.Floors[R.Here].Contains(R.Pos)&&R.FootNo>0);
    Press(40,EKeys::R);
    if(Frame==44)Verify(TEXT("restart"),R.Pos.Equals(R.Start,.015));
    Press(45,EKeys::Three);
    if(Frame==50)Verify(TEXT("S1"),R.Spots[R.Current].Key==TEXT("S1heart"));
    Press(51,EKeys::Four);
    if(Frame==56)Verify(TEXT("S2"),R.Spots[R.Current].Key==TEXT("S2heart"));
    Press(57,EKeys::Seven);
    if(Frame==62)Verify(TEXT("interchange"),R.Spots[R.Current].Key==TEXT("Wuzhou"));
    Press(63,EKeys::Eight);
    if(Frame==68)Verify(TEXT("exhibit"),R.Spots[R.Current].Key==TEXT("Whale"));
    Press(69,EKeys::Nine);
    if(Frame==74)Verify(TEXT("station"),R.Spots[R.Current].Key==TEXT("TrainT1"));
    Press(75,EKeys::Two);
    Press(80,EKeys::M);Press(83,EKeys::MouseScrollUp);
    if(Frame==87)Verify(TEXT("indoor-plan"),R.Map&&!R.Menu&&R.Zoom>1.&&PC->bShowMouseCursor);
    Press(88,EKeys::Escape);Press(92,EKeys::G);Press(96,EKeys::Eight);Press(100,EKeys::E);
    if(Frame==104){
       Verify(TEXT("facility-filter"),R.Menu&&R.Group==8&&R.FacilityFilter==1&&R.MenuItems.Num()>45&&R.Spots[R.MenuItems[0]].Kind==TEXT("wc"));
       Snap(TEXT("Services"));
    }
    Press(106,EKeys::SpaceBar);
    if(Frame==111)Verify(TEXT("guide"),!R.Menu&&!PC->bShowMouseCursor&&R.Guide.Target>=0);
    if(Frame==145){Verify(TEXT("guide-ready"),!R.Guide.Pending&&R.Guide.Target>=0&&R.Guide.Line.Num()>1);Snap(TEXT("Directions"));}
    Press(117,EKeys::T);
    if(Frame==126)Verify(TEXT("follow-on"),R.Guide.Following);
    Press(127,EKeys::W,3);
    if(Frame==131)Verify(TEXT("steer"),!R.Guide.Following&&R.Guide.Target>=0);
    Press(133,EKeys::T);
    if(Frame==136)Verify(TEXT("resume"),R.Guide.Following);
    Press(137,EKeys::T);
    if(Frame==140)Verify(TEXT("manual"),!R.Guide.Following&&R.Guide.Target>=0);
    Press(148,EKeys::M);
    if(Frame==151)Snap(TEXT("LocalMap"));
    Press(153,EKeys::M);Press(157,EKeys::N);
    if(Frame==161)Verify(TEXT("cancel-guide"),R.Guide.Target<0);
    Press(162,EKeys::J);
    if(Frame==166)Verify(TEXT("mute"),R.Muted);
    Press(167,EKeys::J);Press(171,EKeys::L);Press(175,EKeys::L);
    if(Frame==179)Verify(TEXT("night"),LightMode==2&&!R.Muted);
    Press(180,EKeys::L);Press(184,EKeys::H);
    if(Frame==188){Verify(TEXT("help"),R.Help);Snap(TEXT("Controls"));}
    Press(189,EKeys::H);Press(193,EKeys::V);
    if(Frame==197){
       Verify(TEXT("outside"),!R.Active&&Shot==0&&FVector2D(GetActorLocation().Y*.01,GetActorLocation().X*.01).Equals(R.ReturnPos,.002));
       FVector West(136800.,-12600.,230.);
       FVector High(136800.,-12600.,260.);
       FVector South(-45100.,-27700.,1170.);
       bool Guarded=R.OutsideStep(FVector(136800.,-8900.,230.),West)&&
            R.OutsideStep(FVector(136800.,-12600.,5400.),High)&&
            R.OutsideStep(FVector(-45100.,-27700.,4800.),South);
       Verify(TEXT("sealed-at-speed"),Guarded&&West.Y>-10300.&&High.Z>3630.&&South.Z>3890.);
    }
    Press(198,EKeys::V);
    if(Frame==202)Verify(TEXT("reenter"),R.Active&&R.Here==R.ReturnFloor&&R.Pos.Equals(R.ReturnPos,.002)&&R.Floors[R.Here].Contains(R.Pos));
    Press(204,EKeys::G);Press(207,EKeys::Two);Press(211,EKeys::Enter);
    if(Frame==217)Verify(TEXT("directory"),R.Active&&!R.Menu&&R.Floors[R.Here].City==TEXT("T2"));
    Press(220,EKeys::F3);
    if(Frame==224){Verify(TEXT("search-open"),R.Finding&&R.Menu);Snap(TEXT("Find"));}
    Press(225,EKeys::G);Press(228,EKeys::One);Press(231,EKeys::Seven);Press(234,EKeys::One);
    if(Frame==238){
       Verify(TEXT("search-gate"),R.Finding&&R.Query==TEXT("G171")&&R.MenuItems.Num()&&R.Spots[R.MenuItems[0]].Key==TEXT("S2_G171"));
       Snap(TEXT("SearchCode"));
    }
    Press(239,EKeys::Enter);
    if(Frame==243)Verify(TEXT("jump-code"),!R.Menu&&!R.Finding&&R.Spots[R.Current].Key==TEXT("S2_G171"));
    Press(245,EKeys::F3);Press(248,EKeys::W);Press(251,EKeys::C);
    if(Frame==255){Verify(TEXT("search-service"),R.Query==TEXT("WC")&&R.MenuItems.Num()>50&&R.Spots[R.MenuItems[0]].Kind==TEXT("wc"));Snap(TEXT("SearchNearby"));}
    Press(256,EKeys::Delete);Press(260,EKeys::B);Press(263,EKeys::A);Press(266,EKeys::G);
    Press(269,EKeys::Two);Press(272,EKeys::Eight);
    if(Frame==276)Verify(TEXT("search-bag"),R.Query==TEXT("BAG28")&&R.MenuItems.Num()>0&&R.Spots[R.MenuItems[0]].Key==TEXT("belt28"));
    Press(277,EKeys::SpaceBar);
    if(Frame==281)Verify(TEXT("search-guide"),!R.Menu&&!R.Finding&&R.Guide.Target>=0&&R.Spots[R.Guide.Target].Key==TEXT("belt28"));
    Press(283,EKeys::N);
    return false;
 }
 if(Frame<596){
    // Test a public starting point from the directory. Use ordinary controller
    // interaction and verify that getting up returns to the same foot position.
    if(Frame==296){
       int32 Count=0,Mismatched=0;
       for(int32 J=0;J<R.Spots.Num();++J){
          const auto& S=R.Spots[J];if(S.Kind==TEXT("view"))continue;
          R.UseQuery(FString::Printf(TEXT(" p%d "),S.Shot));++Count;
          if(R.MenuItems.IsEmpty()||R.MenuItems[0]!=J)++Mismatched;
       }
       Verify(TEXT("place-ids"),Count>1000&&Mismatched==0);
       UE_LOG(LogTemp,Display,TEXT("PVG_PLACE_CODES tested=%d faults=%d"),Count,Mismatched);
       R.UseQuery(TEXT("  母婴室  "));
       Verify(TEXT("chinese-query"),R.Query==TEXT("母婴室")&&R.MenuItems.Num()>8&&R.Spots[R.MenuItems[0]].Name.Contains(TEXT("母婴室")));
       R.UseQuery(TEXT("ｇ１７１"));
       Verify(TEXT("wide-query"),R.Query==TEXT("G171")&&R.MenuItems.Num()&&R.Spots[R.MenuItems[0]].Key==TEXT("S2_G171"));
       R.SetPage(0);
    }
    if(Frame==296){
        const auto* S=R.Spots.FindByPredicate([](const FDestination& D){return D.Key==TEXT("SitT2");});
        Verify(TEXT("seat-marker"),S!=nullptr);if(!S)return Finish();
        Go(S->Shot);
    }
    if(Frame==317)Verify(TEXT("free-seat"),R.Chair>=0&&R.Nearby<0);
    Press(319,EKeys::E);
    if(Frame==421){
       Verify(TEXT("seated"),R.Seat>=0&&R.Rest>=.9999&&R.FootHeight<1.27&&R.Floors[R.Here].Contains(R.Pos));
       Snap(TEXT("Seated"));
    }
    Press(426,EKeys::Right,23);Press(429,EKeys::P);
    if(Frame==436)Verify(TEXT("pa-off"),R.QuietPA&&!R.Muted);
    Press(439,EKeys::P);if(Frame==448)Verify(TEXT("pa-on"),!R.QuietPA);
    Press(463,EKeys::E);
    if(Frame==584){
       FVector A=GetActorLocation()*.01;
       Verify(TEXT("stood-up"),R.Seat<0&&R.Pos.Equals(R.Start,.016)&&R.Floors[R.Here].Contains(R.Pos)&&
           R.Pos.Equals(V2(A.Y,A.X),.015)&&FMath::Abs(A.Z-R.Floors[R.Here].Z-R.Height)<.015);
       Snap(TEXT("Aisle"));
    }
    return false;
 }
 static const TCHAR* Goals[]={TEXT("TrainT2Intl"),TEXT("S2_G171"),TEXT("S2heart"),TEXT("S2_H170"),TEXT("Whale"),TEXT("Wuzhou"),TEXT("Start"),TEXT("restH105"),TEXT("restG139"),TEXT("T11A"),
    TEXT("AssistT1"),TEXT("Post1"),TEXT("Ride6"),TEXT("Ping16"),TEXT("rest25–26"),TEXT("Aviation"),TEXT("CoachNorth"),
    TEXT("Street3S"),TEXT("CoachSouth"),TEXT("Post2"),TEXT("Bank2"),TEXT("PingD65"),TEXT("Museum"),TEXT("Porcelain"),
    TEXT("C77baby"),TEXT("C77play"),TEXT("RideC77"),TEXT("RideH183"),TEXT("S2_G171"),TEXT("belt28"),TEXT("Power2A"),TEXT("T22A")};
 if(WalkPause>0){--WalkPause;return true;}
 if(Frame==596){Go(101);WalkGoal=0;WalkPhase=0;}
 if(WalkGoal<0||WalkGoal>=UE_ARRAY_COUNT(Goals))return Finish();
 const auto Target=Goals[WalkGoal];
 auto Fail=[&](const TCHAR* Error){
    Verify(Error,false);
    UE_LOG(LogTemp,Display,TEXT("PVG_WALK_STOP %s level=%s point=%.6f %.6f next=%d portal=%d wanted=%s"),
        Error,*R.Floors[R.Here].Id,R.Pos.X,R.Pos.Y,WalkCorner,WalkDoor,Target);
    Snap(TEXT("Stop"));return Finish();
 };
 if(FParse::Param(FCommandLine::Get(),TEXT("AtlasFollowTest"))){
    const int32 Index=R.Spots.IndexOfByPredicate([Target](const FDestination& D){return D.Key==Target;});
    if(Index<0)return Fail(TEXT("follow-destination"));
    if(WalkPhase==0){
       R.GuideTo(Index,true);if(R.Guide.Target!=Index)return Fail(TEXT("follow-guide"));
       Key(EKeys::T,true);WalkPhase=1;return false;
    }
    if(WalkPhase==1){Key(EKeys::T,false);WalkPhase=2;return false;}
    // Run at a mix of normal, slow and brisk walking rates, with two real
    // camera-look inputs per sample. Fast-forward time only inside the harness.
    for(int32 TickNo=0;TickNo<25;++TickNo){
        float Dt=.047f+.004f*((TickNo+WalkGoal)%6);
        if(R.Riding>=0){
           auto D=R.Doors[R.Riding];
           double Prior=R.Travel;
           R.TravelStep(*this,Dt);
           if(R.Riding<0){
              if(D.To!=R.Here||!R.Pos.Equals(D.Q,.001))return Fail(TEXT("follow-landing"));
              UE_LOG(LogTemp,Display,TEXT("PVG_FOLLOW_CHANGE %s %s %s"),*R.Floors[D.From].Id,*R.Floors[D.To].Id,*D.Kind);
           }else if(Prior<D.Duration*.47&&R.Travel>=D.Duration*.47&&D.Kind==TEXT("train")){
              if(FMath::Abs(GetActorLocation().Z*.01-(R.Floors[D.From].Z-4.5+1.645))>.034)return Fail(TEXT("follow-train"));
              Snap(TEXT("Rail"));return true;
           }
        }else if(R.Guide.Target<0){
           if(R.Here!=R.Spots[Index].Floor||!R.Pos.Equals(R.Spots[Index].Pos,.001)||!R.Toast.StartsWith(TEXT("已到达")))return Fail(TEXT("follow-miss"));
           Snap(Target);Verify(Target,true);++WalkGoal;WalkPhase=0;WalkPause=4;return true;
        }else{
           if(!R.Guide.Following)return Fail(TEXT("follow-stopped"));
           V2 Previous=R.Pos;double LastYaw=Yaw;
           bool Look=Frame%37==0&&TickNo==0;
           R.FollowStep(*this,Dt,Look?63.f:0.f,Look?9.f:0.f,(Frame%7)!=0,Frame%39==0);
           double Span=V2::Distance(Previous,R.Pos);
           if(!R.Floors[R.Here].Contains(R.Pos)||Span>(Prefs.GroundSpeed(true,false)+.001)*Dt||!FMath::IsFinite(Yaw)||
                FMath::Abs(FMath::FindDeltaAngleDegrees(LastYaw,Yaw))>9.1)return Fail(TEXT("follow-step"));
           WalkMetres+=Span;
        }
    }
    return true;
 }
 if(WalkPhase==0){
    int32 Index=R.Spots.IndexOfByPredicate([Target](const FDestination& D){return D.Key==Target;});
    if(Index<0)return Fail(TEXT("target-missing"));
    R.GuideTo(Index,true);
    if(R.Guide.Target!=Index)return Fail(TEXT("target-start"));
    WalkPhase=1;
 }
 if(WalkPhase==1){
    if(R.Guide.Target==INDEX_NONE){
       // The lift can drop us directly within the destination's arrival radius.
       // Check the same notification as the player and walk the remaining clear segment.
       const auto* Goal=R.Spots.FindByPredicate([Target](const FDestination& D){return D.Key==Target;});
       if(!Goal||Goal->Floor!=R.Here||V2::Distance(Goal->Pos,R.Pos)>=1.687||
          !R.Toast.StartsWith(TEXT("已到达"))||!R.Floors[R.Here].Clear(R.Pos,Goal->Pos))return Fail(TEXT("lost-target"));
       Course.Reset();Course.Add(R.Pos);Course.Add(Goal->Pos);WalkDoor=INDEX_NONE;
       Verify(TEXT("arrived-at-landing"),true);
    }else if(!R.Route(R.Here,R.Pos,Course,WalkDoor)||Course.IsEmpty())return Fail(TEXT("route"));
    WalkCorner=1;WalkPhase=2;
    R.GuideStep(true);
    if(Course.Num()>1){
       auto Delta=Course[1]-R.Pos;
       Yaw=FMath::RadiansToDegrees(FMath::Atan2(Delta.X,Delta.Y));Pitch=-2.;
       SetActorRotation(FRotator(Pitch,Yaw,0.));
    }
    WalkPause=6;return true;
 }
 if(WalkPhase==2){
    // Accelerated sampling uses the normal step function, body radius, belt velocities
    // and portal inputs. The harness supplies steering. It never sets a position on a route.
    if(WalkCorner==1&&WalkDoor>=0&&WalkGoal<2&&R.Pos.Equals(Course[0],.003))Snap(TEXT("Leg"));
    for(int32 K=0;K<14&&WalkCorner<Course.Num();++K){
       V2 Remaining=Course[WalkCorner]-R.Pos;
       if(Remaining.Size()<.0001){++WalkCorner;continue;}
       double Duration=FMath::Min(.058,Remaining.Size()/4.78);
       V2 Aim=Remaining.GetSafeNormal()*4.78;
       auto& Floor=R.Floors[R.Here];
       for(int32 Id:Floor.Tracks){
          const auto& Belt=R.Tracks[Id];V2 U=Belt.B-Belt.A;
          double L=U.Size();if(L<.01)continue;U/=L;
          double Along=(R.Pos-Belt.A)|U;
          if(Along>=.04&&Along<L-.07&&FMath::Abs((R.Pos-Belt.A)^U)<=Belt.Width*.5){Aim-=U*Belt.Speed;break;}
       }
       const V2 Last=R.Pos;
       Yaw=FMath::RadiansToDegrees(FMath::Atan2(Remaining.X,Remaining.Y));Pitch=-2.;
       R.Drift=Aim;R.Footstep(*this,Aim,float(Duration),true);
       if(!Floor.Contains(R.Pos)||V2::Distance(R.Pos,Last)<.000001)return Fail(TEXT("blocked"));
       WalkMetres+=V2::Distance(R.Pos,Last);
       if(R.Pos.Equals(Course[WalkCorner],.0001))++WalkCorner;
    }
    if(WalkCorner<Course.Num())return true;
    R.Drift=V2::ZeroVector;R.Speed=0.;
    WalkPause=11;
    if(WalkDoor<0){
       WalkPhase=6;
       int32 Ref=R.Spots.IndexOfByPredicate([Target](const FDestination& D){return D.Key==Target;});
       if(Ref<0||R.Here!=R.Spots[Ref].Floor||!R.Pos.Equals(R.Spots[Ref].Pos,.002))return Fail(TEXT("target-miss"));
       Yaw=R.Spots[Ref].Yaw;Pitch=R.Spots[Ref].Pitch;SetActorRotation(FRotator(Pitch,Yaw,0.));
    }else{
       Yaw=R.Doors[WalkDoor].Yaw;Pitch=-3.;
       SetActorRotation(FRotator(Pitch,Yaw,0.));WalkPhase=3;
    }
    return true;
 }
 if(WalkPhase==6){
    Snap(Target);Verify(Target,true);WalkPhase=0;++WalkGoal;WalkPause=4;return true;
 }
 if(WalkPhase==3){
    if(R.Nearby!=WalkDoor)return Fail(TEXT("portal-prompt"));
    if(WalkGoal<3||R.Doors[WalkDoor].Kind==TEXT("stairs"))Snap(TEXT("Portal"));
    Key(EKeys::E,true);WalkPhase=4;return false;
 }
 if(WalkPhase==4){
    Key(EKeys::E,false);
    if(R.Riding==INDEX_NONE&&R.Travel==0.){WalkPhase=5;return false;}
    WalkPhase=5;return true;
 }
 const auto& D=R.Doors[WalkDoor];
 if(R.Riding<0){
    if(R.Here!=D.To||!R.Pos.Equals(D.Q,.03))return Fail(TEXT("landing"));
    UE_LOG(LogTemp,Display,TEXT("PVG_WALK_CHANGE %s -> %s  %s"),*R.Floors[D.From].Id,*R.Floors[D.To].Id,*D.Kind);
    if(WalkGoal<2)Snap(TEXT("Landed"));
    WalkPhase=1;WalkPause=6;return true;
 }
 if(R.Riding!=WalkDoor)return Fail(TEXT("wrong-portal"));
 const double Before=R.Travel;
 for(int32 I=0;I<5&&R.Riding>=0;++I)R.TravelStep(*this,1.f/30.f);
 if(Before<D.Duration*.46&&R.Travel>=D.Duration*.46&&D.Kind!=TEXT("lift")){
    Snap(D.Kind);
    if(D.Kind==TEXT("train")&&FMath::Abs(GetActorLocation().Z*.01-(R.Floors[D.From].Z-4.5+1.645))>.03)return Fail(TEXT("shuttle-car"));
 }
 return true;
}
