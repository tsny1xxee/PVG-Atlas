#include "AtlasFly.h"
#include "Passenger.h"
#include "Components/StaticMeshComponent.h"
#include "GameFramework/PlayerController.h"
#include "InputKeyEventArgs.h"
#include "InputCoreTypes.h"
#include "UnrealClient.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"

// Optional game-process checks. Uses the same movement, guidance and rendering paths
// as the local player. The controller is stepped faster between requested stills.
bool AAtlasFly::TestMetro(APlayerController* PC)
{
 using namespace Passenger;
 const int32 F=++TestFrame;
 auto Check=[&](FString Label,bool Ok){
    if(!Ok)++TestErrors;
    UE_LOG(LogTemp,Display,TEXT("PVG_METRO %s %s"),*Label,Ok?TEXT("PASS"):TEXT("FAIL"));
 };
 auto End=[&](){
    UE_LOG(LogTemp,Display,TEXT("PVG_METRO_DONE failures=%d frames=%d runs=%d shots=%d"),TestErrors,F,WalkGoal,WalkShots);
    MetroTest=false;FPlatformMisc::RequestExit(false);return true;
 };
 auto Fail=[&](FString Message){Check(Message,false);return End();};
 if(!Walk||!Walk->Guide.Ready||F>18000)return Fail(TEXT("watchdog"));
 auto& R=*Walk;
 auto& S=R.Shuttle;
 // Render a continuous first-person preview using the normal F4 itinerary.
 // Only a command-line capture can activate this block. Movement is time-lapsed
 // in small steps. Boarding, the two door cycles and the end of each ride stay slow.
 if(FParse::Param(FCommandLine::Get(),TEXT("AtlasMetroFilm"))){
    if(WalkOut.IsEmpty())return Fail(TEXT("film-directory"));
    if(F==1){
       R.ShuttleJourney(*this,false,false,false);
       if(R.Guide.Target<0||!R.Guide.Following)return Fail(TEXT("film-start"));
       WalkGoal=R.Guide.Target;WalkPhase=WalkPause=0;
       R.Lights(*this,.03f,true);
    }
    if(F<38||FScreenshotRequest::IsScreenshotRequested())return true;
    constexpr float Frame=1.f/30.f;
    R.ToastAge=FMath::Max(0.f,R.ToastAge-Frame);
    if(R.Guide.Target<0&&R.Riding<0){
       if(++WalkPause>68){
          Check(TEXT("film-end"),R.Here==R.Spots[WalkGoal].Floor&&R.Pos.Equals(R.Spots[WalkGoal].Pos,.001)&&WalkPhase==3);
          UE_LOG(LogTemp,Display,TEXT("PVG_FILM_DONE frames=%d faults=%d"),WalkShots,TestErrors);
          return End();
       }
    }else if(WalkShots>=32){
       if(R.Riding>=0){
          const auto& D=R.Doors[R.Riding];
          const double Border=FMath::Min(R.Travel,D.Duration-R.Travel);
          const bool Train=D.Kind==TEXT("train");
          const double U=FMath::Clamp((Border-(Train?2.7:1.05))/(Train?4.25:1.4),0.,1.);
          const double Gain=1.+(Train?3.:1.12)*U*U*(3.-2.*U);
          if(!Train)S.StepFlights(GetActorLocation(),Frame*(Gain-1.),R.Riding);
          for(int32 K=0;K<5&&R.Riding>=0;++K)R.TravelStep(*this,float(Frame*Gain/5.));
          if(R.Riding<0)++WalkPhase;
       }else{
          if(!R.Guide.Following)return Fail(TEXT("film-route"));
          if(R.Guide.Pending||R.Guide.Level!=R.Here)R.GuideStep(true);
          const double Pace=1.+.75*FMath::Clamp((R.Guide.Distance-2.)/6.,0.,1.)*FMath::Clamp((R.Guide.Pace-1.7)/3.,0.,1.);
          for(int32 K=0;K<3&&R.Guide.Target>=0&&R.Riding<0;++K)R.FollowStep(*this,float(Frame*Pace/3.),0.,0.,true,false);
       }
    }
    FScreenshotRequest::RequestScreenshot(WalkOut/FString::Printf(TEXT("ride_%05d.png"),WalkShots++),true,false);
    return true;
 }
 auto Press=[&](const FKey& Key,bool Down){
    PC->InputKey(FInputKeyEventArgs::CreateSimulated(Key,Down?IE_Pressed:IE_Released,Down?1.f:0.f));
 };
 auto Key=[&](int32 When,const FKey& K,int32 Duration=2){
    if(F==When||F==When+Duration)Press(K,F==When);
 };
 auto Id=[&](const FString& KeyName){return R.Spots.IndexOfByPredicate([&](const auto& L){return L.Key==KeyName;});};
 auto Snap=[&](FString Label,int32 Frames=12){
    if(WalkOut.IsEmpty())return false;
    MetroLabel=Label;WalkPause=Frames;
    R.Lights(*this,.03f,true);
    return true;
 };
 auto EyeZ=[&](){return GetActorLocation().Z*.01-1.645;};
 auto AtPortal=[&](const FPortal& D,double Gap=0.){
    R.Here=D.From;R.Pos=D.P-V2(D.Run*Gap,0.);
    R.Riding=-1;R.Guide.Reset();R.Height=R.FootHeight=1.645;R.Invite=R.ToastAge=0.;
    R.Drift=V2::ZeroVector;R.Speed=0.;R.Airborne=false;
    SetActorLocationAndRotation(FVector(R.Pos.Y,R.Pos.X,R.Floors[R.Here].Z+1.645)*100.,FRotator(0,D.Run*90.,0));
    Yaw=D.Run*90.;Pitch=0.;R.NearbyPortal(*this);
 };
 if(F<=168){
    if(F==8){
       Check(TEXT("loaded-assemblies"),S.Cars.Num()>=88&&S.Flights.Num()==16&&S.Ceiling.Num()==5);
       Check(TEXT("public-places"),R.Spots.Num()>=1312&&R.Doors.Num()==362);
       Check(TEXT("room-index"),Id(TEXT("APMT1INFO"))>=0&&Id(TEXT("APMT1IWATER"))>=0);
       for(auto Flight:S.Flights)if(!Flight.Mesh.IsValid()||Flight.Pitch.Size()<23.||Flight.Pitch.Size()>39.)return Fail(TEXT("tread-geometry"));
    }
    Key(12,EKeys::LeftShift,4);Key(13,EKeys::F4);
    if(F==18){
       Check(TEXT("quick-f4"),R.Current==Id(TEXT("APMT1"))&&R.Guide.Target==Id(TEXT("APMS1H"))&&R.Guide.Following);
       int32 Step=S.Flights.IndexOfByPredicate([&](const FMovingFlight& Flight){return Flight.Door==R.Guide.Leg;});
       if(Step<0)return Fail(TEXT("quick-flight"));
       MetroTrain=Step;MetroFloor=S.Flights[Step].Mesh->GetComponentLocation().Z;
    }
    Key(19,EKeys::N);
    if(F==23){
       Check(TEXT("manual-takeover"),R.Guide.Target<0&&R.Riding<0);
       Check(TEXT("tread-motion"),FMath::Abs(S.Flights[MetroTrain].Mesh->GetComponentLocation().Z-MetroFloor)>.064);
    }
    Key(24,EKeys::W,82);Key(26,EKeys::LeftShift,44);
    Key(109,EKeys::LeftShift,11);
    if(F==112){
       Check(TEXT("walk-onto-escalator"),R.Riding>=0&&R.Doors[R.Riding].Extra==TEXT("APMD")&&R.Doors[R.Riding].To!=R.Here);
       MetroFloor=R.Travel;
    }
    if(F==119)Check(TEXT("accelerated-descent"),R.Riding>=0&&R.Travel-MetroFloor>.33&&S.Fast);
    if(F==122){
       if(R.Riding<0)return Fail(TEXT("manual-descent"));
       R.TravelStep(*this,45.f);
       Check(TEXT("manual-b1"),R.Floors[R.Here].Id==TEXT("T1B")&&FMath::Abs(EyeZ()+8.173)<.001&&R.Riding<0);
       const int32 Car=R.Doors.IndexOfByPredicate([&](const FPortal& D){
           return D.From==R.Here&&D.Kind==TEXT("train")&&D.Flow==1&&D.Run>0;
       });
       if(Car<0)return Fail(TEXT("manual-train-link"));
       WalkDoor=Car;AtPortal(R.Doors[Car],1.965);
       Check(TEXT("platform-reach"),R.Nearby==Car);
    }
    Key(125,EKeys::E);
    if(F==130){
       Check(TEXT("e-to-board"),R.Riding==WalkDoor);
       if(R.Riding!=WalkDoor)return End();
       R.TravelStep(*this,26.f);
       Check(TEXT("tunnel-road-clearance"),S.Progress>.4&&S.Progress<.57&&R.Fade==0.&&FMath::Abs(EyeZ()+12.673)<.02);
       double Previous=Yaw;R.TravelStep(*this,.01f,182.f,14.f);
       Check(TEXT("look-in-car"),S.FreeLook&&FMath::Abs(FMath::FindDeltaAngleDegrees(Previous,double(Yaw)))>13.);
    }
    Key(133,EKeys::Escape);
    if(F==137){Check(TEXT("pause"),Prefs.Open);MetroFloor=R.Travel;}
    if(F==143)Check(TEXT("pause-holds-train"),R.Travel==MetroFloor);
    Key(144,EKeys::Escape);
    if(F==149)Check(TEXT("resume"),!Prefs.Open&&R.Travel>MetroFloor);
    Key(150,EKeys::V);
    if(F==154){
       bool Released=S.From<0&&!R.Active&&R.Riding<0;
       for(const auto& Part:S.Cars){
          Released&=Part.Mesh.IsValid()&&Part.Mesh->IsVisible()&&Part.Mesh->GetComponentLocation().Equals(Part.Base,.025);
       }
       Check(TEXT("flight-clears-moving-train"),Released);
       Go(100);
    }
    if(F==160){
       int32 Gates=0,Failures=0,Flights=0,StairsFaults=0;
       for(int32 Ref=0;Ref<R.Doors.Num();++Ref){
          const auto& D=R.Doors[Ref];
          if(D.Kind==TEXT("train")){
             ++Gates;
             AtPortal(D);R.Board(*this,Ref);
             bool Ok=R.Floors[D.From].Contains(D.P)&&R.Floors[D.To].Contains(D.Q);
             const double Distance=(D.Q-D.P).Size();
             Ok&=Distance>1800.&&Distance<1930.;
             R.TravelStep(*this,2.235f);
             Ok&=S.Closed>.999&&S.Progress<1.e-7;
             R.TravelStep(*this,float(D.Duration*.248-R.Travel));
             const double Fall=EyeZ()-R.Floors[D.From].Z;
             Ok&=Fall<-.12&&Fall>-4.46&&S.Motor>.5;
             R.TravelStep(*this,float(D.Duration*.5-R.Travel));
             const V2 Mid=(D.P+D.Q)*.5;
             Ok&=V2::Distance(R.Pos,Mid)<.04&&FMath::Abs(EyeZ()+12.673)<.02;
             int32 Bodies=0,GateLeaves=0,DoorLeaves=0,Hidden=0;
             for(const auto& Part:S.Cars){
                if(Part.Side!=S.Side||!Part.Mesh.IsValid())continue;
                auto* C=Part.Mesh.Get();
                if(Part.Station==S.From){
                   FVector Goal=Part.Base;
                   if(!Part.Platform)Goal+=S.Translation;
                   Goal.X-=Part.Slide*89.2;
                   Ok&=C->GetComponentLocation().Equals(Goal,.05)&&C->IsVisible();
                   if(Part.Platform)++GateLeaves;else if(Part.Slide)++DoorLeaves;else ++Bodies;
                }else if(Part.Station==S.To&&!Part.Platform&&!C->IsVisible())++Hidden;
             }
             Ok&=Bodies>=4&&GateLeaves>=4&&DoorLeaves>=4&&Hidden>=8&&R.Fade==0.;
             R.TravelStep(*this,float(D.Duration-.176-R.Travel));
             Ok&=S.Progress>.999999&&S.Closed<.000001&&(R.Pos-D.Q).Size()<.01;
             R.TravelStep(*this,.33f);
             Ok&=R.Here==D.To&&R.Riding<0&&S.From<0&&R.Pos.Equals(D.Q,.002);
             if(!Ok)++Failures;
          }else if(D.Extra.StartsWith(TEXT("APM"))){
             ++Flights;AtPortal(D);R.Board(*this,Ref);
             double Z=EyeZ();const double Step=(R.Floors[D.To].Z>R.Floors[D.From].Z)?1.:-1.;
             bool Ok=R.Floors[D.From].Contains(D.P)&&R.Floors[D.To].Contains(D.Q);
             while(R.Riding>=0){
                FVector Old=GetActorLocation();
                R.TravelStep(*this,.047f);
                Ok&=FVector::Dist(Old,GetActorLocation())<15.&&(EyeZ()-Z)*Step>-.035&&R.Fade==0.;
                Z=EyeZ();
             }
             Ok&=R.Here==D.To&&R.Pos.Equals(D.Q,.002)&&FMath::Abs(EyeZ()-R.Floors[D.To].Z)<.002;
             if(!Ok)++StairsFaults;
          }
       }
       UE_LOG(LogTemp,Display,TEXT("PVG_METRO_LINKS cars=%d faults=%d flights=%d faults=%d"),Gates,Failures,Flights,StairsFaults);
       Check(TEXT("every-door-both-directions"),Gates==160&&Failures==0);
       Check(TEXT("every-flight-both-directions"),Flights==16&&StairsFaults==0);
       Go(100);WalkGoal=0;WalkPhase=0;
    }
    return false;
 }
 if(WalkPause>0){
    if(--WalkPause==0&&!MetroLabel.IsEmpty()){
       if(FScreenshotRequest::IsScreenshotRequested()){WalkPause=1;return true;}
       FScreenshotRequest::RequestScreenshot(WalkOut/(MetroLabel+TEXT(".png")),true,false);
       ++WalkShots;MetroLabel.Reset();
    }
    return true;
 }
 if(WalkGoal>=8){
    Check(TEXT("stereo-audio"),!R.HasAudio||(R.Queues>16&&R.Peaks>50&&R.Peaks<32766));
    return End();
 }
 const int32 Way=WalkGoal%4;
 const bool Reverse=WalkGoal>=4,East=Way%2==1,Intl=Way>=2;
 const FString Flag=Intl?TEXT("I"):TEXT("");
 const FString T=FString(East?TEXT("APMT2"):TEXT("APMT1"))+Flag;
 const FString Satellite=FString(East?TEXT("APMS2"):TEXT("APMS1"))+Flag;
 const FString Prefix=FString::Printf(TEXT("%d_"),WalkGoal+1);
 const FKey Keys[]={EKeys::F4,EKeys::F5,EKeys::F6,EKeys::F7};
 if(WalkPhase==0){
    MetroGoal=Id(Reverse?T:FString(East?TEXT("APMS2"):TEXT("APMS1"))+(Intl?TEXT("G"):TEXT("H")));
    WalkDoor=-1;MetroStages=MetroTrain=MetroBad=0;MetroRoll=WalkMetres=0.;
    if(Reverse){
       Go(R.Spots[Id(Satellite)].Shot);R.GuideTo(MetroGoal,true);R.Guide.Following=true;
       WalkPhase=2;return true;
    }
    Press(Keys[Way],true);WalkPhase=1;return false;
 }
 if(WalkPhase==1){Press(Keys[Way],false);WalkPhase=2;return false;}
 if(WalkPhase==2){
    Check(Prefix+TEXT("start"),R.Guide.Target==MetroGoal&&R.Guide.Following&&(Reverse||R.Spots[R.Current].Shot==(East?101:100)));
    WalkPhase=3;
    if(!Reverse&&Snap(Prefix+TEXT("01_Entrance")))return true;
 }
 for(int32 K=0;K<21;++K){
    constexpr float Dt=.043f;
    if(R.Riding>=0){
       int32 Ref=R.Riding;
       const auto D=R.Doors[Ref];
       const bool Train=D.Kind==TEXT("train");
       const bool APM=D.Extra.StartsWith(TEXT("APM"));
       if(WalkDoor!=Ref){
          WalkDoor=Ref;
          if(Train){
             ++MetroTrain;
             if(D.Flow!=(Intl?2:1)||R.Floors[D.To].Id.Left(2)!=(Reverse?T:Satellite).Mid(3,2))++MetroBad;
          }else if(APM){
             ++MetroStages;
             if(D.Flow!=(Intl?2:1))++MetroBad;
          }
       }
       const double Before=R.Travel/D.Duration;
       const FVector Last=GetActorLocation();
       R.TravelStep(*this,Dt);
       const double Now=R.Riding<0?1.:R.Travel/D.Duration;
       if(Train||APM){
          const double DS=FVector::Dist(GetActorLocation(),Last)*.01;
          if(R.Fade!=0.||DS>(Train?2.11:.19))++MetroBad;
          if(Train)MetroRoll+=DS;
       }
       if(R.Riding<0){
          if(R.Here!=D.To||!R.Pos.Equals(D.Q,.001))return Fail(Prefix+TEXT("landing"));
          if(APM&&MetroStages==1&&Snap(Prefix+TEXT("05_Hall")))return true;
          if(Train&&Snap(Prefix+TEXT("10_Arrive")))return true;
       }else if(APM){
          if(Before<.096&&Now>=.096&&MetroStages==1&&Snap(Prefix+TEXT("03_Comb")))return true;
          if(Before<.49&&Now>=.49&&Snap(Prefix+(MetroStages==1?TEXT("04_Down"):TEXT("11_Up"))))return true;
          if(Before<.814&&Now>=.814&&MetroStages==1&&Snap(Prefix+TEXT("04b_Lower")))return true;
       }else if(Train){
          if(Before<.033&&Now>=.033&&Snap(Prefix+TEXT("07_Doors")))return true;
          if(Before<.159&&Now>=.159&&Snap(Prefix+TEXT("08_Leaving")))return true;
          if(Before<.593&&Now>=.593&&Snap(Prefix+TEXT("09_Rail")))return true;
       }
    }else if(R.Guide.Target<0){
       Check(Prefix+TEXT("destination"),R.Here==R.Spots[MetroGoal].Floor&&R.Pos.Equals(R.Spots[MetroGoal].Pos,.001));
       Check(Prefix+TEXT("escalators"),MetroStages==2);
       Check(Prefix+TEXT("transfer"),MetroTrain==1&&MetroRoll>1800.&&MetroRoll<1930.);
       Check(Prefix+TEXT("continuous"),MetroBad==0);
       UE_LOG(LogTemp,Display,TEXT("PVG_METRO_JOURNEY id=%d foot=%.2f rail=%.2f stairs=%d trains=%d faults=%d"),
             WalkGoal+1,WalkMetres,MetroRoll,MetroStages,MetroTrain,MetroBad);
       ++WalkGoal;WalkPhase=0;Snap(Prefix+TEXT("12_Destination"));
       return true;
    }else{
       if(!R.Guide.Following)return Fail(Prefix+TEXT("blocked"));
       if(R.Guide.Pending||R.Guide.Level!=R.Here)R.GuideStep(true);
       const double Gap=R.Guide.Distance;
       const V2 P=R.Pos;
       R.FollowStep(*this,Dt,0.,0.,true,false);
       WalkMetres+=V2::Distance(P,R.Pos);
       if(R.Riding<0&&R.Guide.Leg>=0){
          const FPortal& L=R.Doors[R.Guide.Leg];
          if(L.Extra.StartsWith(TEXT("APM"))&&MetroStages==0&&Gap>=6.1&&R.Guide.Distance<6.1&&Snap(Prefix+TEXT("02_Entry")))return true;
          if(L.Kind==TEXT("train")&&Gap>=5.91&&R.Guide.Distance<5.91&&Snap(Prefix+TEXT("06_Platform")))return true;
       }
    }
 }
 return true;
}
