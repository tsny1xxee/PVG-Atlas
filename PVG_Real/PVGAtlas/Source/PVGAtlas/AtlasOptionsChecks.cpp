#include "AtlasFly.h"
#include "Passenger.h"
#include "Camera/CameraComponent.h"
#include "Components/DirectionalLightComponent.h"
#include "GameFramework/PlayerController.h"
#include "InputKeyEventArgs.h"
#include "InputCoreTypes.h"
#include "Misc/Paths.h"
#include "UnrealClient.h"
#include "HAL/IConsoleManager.h"

// Opt-in QA. No system input, saved player profile or desktop focus is used.
void AAtlasFly::TestOptions(APlayerController* PC)
{
 using namespace AtlasPrefs;
 const int32 F=++TestFrame;
 auto Verify=[&](const TCHAR* What,bool Good){
    if(!Good)++TestErrors;
    UE_LOG(LogTemp,Display,TEXT("PVG_OPTIONS %s %s"),What,Good?TEXT("PASS"):TEXT("FAIL"));
 };
 auto Press=[&](int32 Start,FKey K,int32 Frames=2){
    if(F==Start||F==Start+Frames){
       PC->InputKey(FInputKeyEventArgs::CreateSimulated(K,F==Start?IE_Pressed:IE_Released,F==Start?1.f:0.f));
    }
 };
 int32 W,H;PC->GetViewportSize(W,H);
 auto& S=Prefs;
 auto Point=[&](int32 T,double X,double Y){
    if(T==F)TestPoint=Origin(W,H)+FVector2D(X,Y)*Scale(W,H);
 };
 auto Click=[&](int32 T,double X,double Y){Point(T,X,Y);Press(T,EKeys::LeftMouseButton);};
 auto NavClick=[&](int32 T,double X,double Y){
    if(T==F)TestPoint=DirectoryOrigin(W,H)+FVector2D(X,Y)*UiScale(W,H);
    Press(T,EKeys::LeftMouseButton);
 };
 auto Snap=[&](const TCHAR* Name){
    if(!OptionsOut.IsEmpty()&&!FScreenshotRequest::IsScreenshotRequested())
       FScreenshotRequest::RequestScreenshot(OptionsOut/(FString(Name)+TEXT(".png")),true,false);
 };
 auto Finish=[&](){
    UE_LOG(LogTemp,Display,TEXT("PVG_OPTIONS_DONE failures=%d frames=%d reload=%d"),TestErrors,F,int(ReloadTest));
    FPlatformMisc::RequestExit(false);
 };
 if(!Walk||!Sun){Verify(TEXT("world"),false);Finish();return;}
 auto& R=*Walk;
 if(ReloadTest){
    if(F==22){
       Verify(TEXT("restart-clock"),S.V[Minute]==360&&FMath::Abs(Sun->Intensity-4.2f)<.01f);
       Verify(TEXT("restart-preferences"),S.V[Walking]==35&&R.Muted&&S.V[ClipFree]&&S.V[Volume]==50);
       Verify(TEXT("restart-optics"),Optics->FieldOfView==82.f&&S.V[Fov]==82);
       Finish();
    }
    return;
 }
 static FVector Start;
 static FRotator View;
 static double JumpMax=0.,SpeedMax=0.,PreviousHeight=0.;
 if(F==14){
    Verify(TEXT("default"),R.Active&&Shot==100&&S.Isolated&&S.V[Minute]==720&&S.V[ClipFree]==1);
    Start=GetActorLocation();Snap(TEXT("01_Welcome"));
 }
 Press(15,EKeys::Escape);
 if(F==19)Verify(TEXT("esc"),S.Open&&!IsNavigating()&&PC->bShowMouseCursor);
 Click(20,36+140*3+65,411);
 if(F==24)Verify(TEXT("sunset"),S.V[Minute]==1050&&LightMode==1&&FMath::Abs(Sun->Intensity-7.82f)<.01f);
 Press(23,EKeys::W,15);Press(26,EKeys::SpaceBar);Press(30,EKeys::M);Press(34,EKeys::V);
 if(F==38){
    Verify(TEXT("modal"),S.Open&&R.Active&&!R.Airborne&&!IsNavigating()&&Start.Equals(GetActorLocation(),.01));
    Snap(TEXT("02_Time"));
 }
 Point(40,TimeLeft,TimeY);Press(40,EKeys::LeftMouseButton,7);
 if(F==43){
    Verify(TEXT("midnight"),S.V[Minute]<=1&&Darkness>.99f&&S.Drag==Minute);
    TestPoint=Origin(W,H)+FVector2D(TimeRight,TimeY)*Scale(W,H);
 }
 if(F==49)Verify(TEXT("drag"),S.V[Minute]==1439&&LightMode==2&&S.Drag<0);
 Press(50,EKeys::Right);
 if(F==54)Verify(TEXT("time-wrap"),S.V[Minute]==0);
 Press(55,EKeys::Left);
 Click(59,675,497);Click(63,TrackLeft+64,RowY(Exposure));
 if(F==67){
    Verify(TEXT("clock-rate"),S.V[ClockRate]==4&&S.V[Minute]==1439);
    const float Bias=Optics->PostProcessSettings.AutoExposureBias;
    UE_LOG(LogTemp,Display,TEXT("PVG_EXPOSURE set_ev=%+.1f camera_bias=%.3f"),S.V[Exposure]*.1,Bias);
    Verify(TEXT("exposure"),S.V[Exposure]==-11&&FMath::Abs(Bias-1.2f)<.01f);
 }
 Press(68,EKeys::Escape);
 if(F==75)Verify(TEXT("resume"),!S.Open&&!PC->bShowMouseCursor&&!S.WriteFailed);
 if(F==92)Verify(TEXT("auto-clock-midnight"),S.V[Minute]<6&&S.V[Minute]>=0);
 Press(93,EKeys::Escape);Press(97,EKeys::R);
 if(F==101)Verify(TEXT("defaults-confirm"),S.Open&&S.Confirm==AtlasPrefs::Reset&&!S.ConfirmYes);
 Click(102,512,490);
 if(F==106)Verify(TEXT("defaults"),S.Open&&S.Confirm<0&&S.V[Minute]==720&&!S.V[ClockRate]&&!S.V[Exposure]);
 Click(107,236,135);
 if(F==111){Verify(TEXT("movement-tab"),S.Page==1);Snap(TEXT("03_Movement"));}
 Click(112,TrackRight,RowY(Walking));
 Click(116,TrackLeft,RowY(Flight));
 Click(120,TrackLeft,RowY(Sensitivity));
 Click(124,648,RowY(Invert));
 Click(128,539,RowY(Bob));
 Click(132,550,RowY(ClipFree));
 if(F==136){
    float MX=100,MY=50;S.Mouse(MX,MY);
    Verify(TEXT("speed-sliders"),S.V[Walking]==80&&S.V[Flight]==50&&S.GroundSpeed(true,false)==20.);
    Verify(TEXT("mouse"),FMath::Abs(MX-20)<.01f&&FMath::Abs(MY+10)<.01f&&!S.V[Bob]&&!S.V[ClipFree]);
 }
 Press(137,EKeys::Tab);
 if(F==141){Verify(TEXT("graphics-tab"),S.Page==2);Snap(TEXT("04_Graphics"));}
 Click(142,325,RowY(Detail));
 Click(146,426.5,RowY(Fov));
 Click(150,490,RowY(Limit));
 Click(154,646,RowY(Sync));
 Click(158,555,RowY(Hud));
 Click(162,652,RowY(Counter));
 if(F==166){
    auto Value=[](const TCHAR* Key){auto* CV=IConsoleManager::Get().FindConsoleVariable(Key);return CV?CV->GetInt():-1;};
    Verify(TEXT("quality"),Performance&&Value(TEXT("r.ScreenPercentage"))==73);
    Verify(TEXT("fps-vsync"),Value(TEXT("t.MaxFPS"))==60&&Value(TEXT("r.VSync"))==1);
    Verify(TEXT("lens-hud"),FMath::Abs(Optics->FieldOfView-82.f)<.1f&&!Info&&S.V[Counter]);
 }
 Click(167,516,130);
 if(F==171){Verify(TEXT("audio-tab"),S.Page==3);Snap(TEXT("05_Audio"));}
 Click(172,426.5,RowY(Volume));Click(176,TrackLeft,RowY(Ambient));
 Click(180,TrackLeft,RowY(Steps));Click(184,TrackLeft,RowY(Voice));
 Click(188,660,RowY(Mute));Click(192,536,RowY(Announcement));
 if(F==196)Verify(TEXT("audio-controls"),R.Muted&&R.QuietPA&&S.V[Volume]==50&&!S.V[Ambient]&&!S.V[Steps]&&!S.V[Voice]);
 Click(197,672,127);
 if(F==201){Verify(TEXT("bindings-tab"),S.Page==4&&S.Open);Snap(TEXT("06_Keys"));}
 Click(202,320,810);
 if(F==206){Verify(TEXT("quit-dialog"),S.Open&&S.Confirm==Exit&&!S.ConfirmYes);Snap(TEXT("07_Exit"));}
 Press(207,EKeys::Escape);
 if(F==211)Verify(TEXT("cancel-quit"),S.Open&&S.Confirm<0&&!Info);
 Click(212,110,807);Click(216,510,490);
 Click(220,607,808);
 if(F==224)Verify(TEXT("reset-applied"),!S.Open&&Info&&!R.Muted&&!R.QuietPA&&S.V[Flight]==180&&S.V[Walking]==34&&!Performance);
 if(F==225){Start=GetActorLocation();PreviousHeight=R.Height;}
 Press(226,EKeys::SpaceBar);
 if(F>=229&&F<=287)JumpMax=FMath::Max(JumpMax,R.JumpHeight);
 if(F==234)Verify(TEXT("takeoff"),R.Airborne&&GetActorLocation().Z>Start.Z+20.);
 Press(235,EKeys::SpaceBar);
 if(F==249){Verify(TEXT("jump-peak"),R.JumpHeight>.704&&R.JumpHeight<.755);Snap(TEXT("08_Jump"));}
 if(F==279){
    Verify(TEXT("landing-single"),!R.Airborne&&JumpMax>.70&&R.FootHeight==PreviousHeight&&Start.Equals(GetActorLocation(),.02));
    UE_LOG(LogTemp,Display,TEXT("PVG_MOTION apex=%.3f eye_m=%.3f"),JumpMax,R.FootHeight);
 }
 Press(281,EKeys::W,33);Press(298,EKeys::LeftShift,16);
 if(F==297)Verify(TEXT("walk-speed"),R.Speed>3.0&&R.Speed<3.6&&R.Floors[R.Here].Contains(R.Pos));
 if(F>=300&&F<315)SpeedMax=FMath::Max(SpeedMax,R.Speed);
 if(F==317){
    Verify(TEXT("sprint-speed"),SpeedMax>7.5&&SpeedMax<=8.501);
    UE_LOG(LogTemp,Display,TEXT("PVG_MOTION sprint=%.3f walk_set=%.1f"),SpeedMax,S.GroundSpeed(false,false));
 }
 Press(318,EKeys::R);
 if(F==322){Start=GetActorLocation();View=GetActorRotation();}
 Press(323,EKeys::V);
 if(F==327){
    Verify(TEXT("in-place-flight"),!R.Active&&Start.Equals(GetActorLocation(),.02)&&View.Equals(GetActorRotation(),.01)&&R.Enclosed(Start));
    Snap(TEXT("09_FlyInside"));
 }
 Press(328,EKeys::E,77);Press(328,EKeys::LeftShift,77);
 if(F==363)Verify(TEXT("fly-lift"),!R.Active&&GetActorLocation().Z>Start.Z+1920.);
 if(F==406){
    Verify(TEXT("fly-through-roof"),!R.Active&&!R.Enclosed(GetActorLocation())&&GetActorLocation().Z>Start.Z+4800.);
    UE_LOG(LogTemp,Display,TEXT("PVG_MOTION flight_start=%.3f flight_end=%.3f"),Start.Z*.01,GetActorLocation().Z*.01);
 }
 Press(408,EKeys::Escape);
 if(F==412)Verify(TEXT("flight-settings"),!R.Active&&S.Open&&PC->bShowMouseCursor);
 Press(413,EKeys::Escape);Press(417,EKeys::V);
 if(F==421)Verify(TEXT("fall-over-roof"),R.Outside()&&R.Airborne&&R.Body.Velocity<0.&&R.Pos.Equals(R.ReturnPos,.002)&&GetActorLocation().Z>4500.);
 Press(422,EKeys::Nine);
 if(F==426)Start=GetActorLocation();
 Press(427,EKeys::V);
 if(F==431)Verify(TEXT("underground"),!R.Active&&Start.Z<160.&&Start.Equals(GetActorLocation(),.01));
 Press(432,EKeys::V);
 if(F==436)Verify(TEXT("station-return"),R.Indoors()&&Start.Equals(GetActorLocation(),.02)&&R.Floors[R.Here].Contains(R.Pos));
 Press(437,EKeys::One);Press(442,EKeys::M);
 if(F==446){Verify(TEXT("M-floor"),R.Map&&!bMap&&PC->bShowMouseCursor);Start=GetActorLocation();Snap(TEXT("10_FloorPlan"));}
 NavClick(447,286,-37);
 if(F==451){
    Verify(TEXT("M-views"),bDirectory&&bIndoorGallery&&!R.Map&&R.Active&&Start.Equals(GetActorLocation(),.03));
    TSet<int32> Seen;
    for(int32 I=0;I<ViewCount();++I){
       auto* Index=R.ShotIndex.Find(DirectoryId(I));
       if(!Index)continue;
       const auto& Spot=R.Spots[*Index];
       if(R.Floors[Spot.Floor].Contains(Spot.Pos)&&R.Locate(Spot.Floor,Spot.Pos)>=0&&!DirectoryTitle(I).IsEmpty())Seen.Add(Spot.Shot);
    }
    Verify(TEXT("indoor-51"),Seen.Num()==51&&ViewCount()==51);
    Snap(TEXT("11_Terminals"));
 }
 NavClick(452,719,-37);
 if(F==456){Verify(TEXT("M-exterior-list"),bDirectory&&!bIndoorGallery&&ViewCount()==64&&!R.Menu&&R.Active&&Start.Equals(GetActorLocation(),.03));Snap(TEXT("12_Viewpoints"));}
 NavClick(457,90,-38);NavClick(461,721,-37);
 if(F==465){
    Verify(TEXT("M-airfield"),bMap&&!bDirectory&&!R.Map&&R.Active&&Start.Equals(GetActorLocation(),.03));
    Snap(TEXT("13_Airfield"));
 }
 Press(466,EKeys::Tab);
 if(F==470)Verify(TEXT("module-tab"),!R.Menu&&!bMap&&bDirectory&&bIndoorGallery);
 Press(471,EKeys::Z);
 if(F==475)Verify(TEXT("module-scope"),bDirectory&&!bIndoorGallery&&!R.Menu);
 NavClick(476,25+2*308+70,143+37*7+18);
 if(F==480)Verify(TEXT("cross-to-viewpoint"),!IsNavigating()&&!R.Active&&Shot==54&&!PC->bShowMouseCursor);
 Press(481,EKeys::M);
 if(F==485)Verify(TEXT("flight-map"),bMap&&!R.Active);
 Press(486,EKeys::Tab);
 if(F==490)Verify(TEXT("flight-views"),bDirectory);
 NavClick(491,901,-37);
 if(F==495){Verify(TEXT("flight-indoors"),R.Menu&&!bDirectory&&!R.Active);Snap(TEXT("14_Places"));}
 NavClick(496,25+2*123+58,109);NavClick(500,102,181);
 if(F==504)Verify(TEXT("cross-to-terminal"),R.Active&&!IsNavigating()&&R.Floors[R.Here].City==TEXT("T2"));
 Press(505,EKeys::F3);Press(510,EKeys::M);Press(514,EKeys::G);
 if(F==518)Verify(TEXT("search-consumes-letters"),R.Menu&&R.Finding&&R.Query==TEXT("MG"));
 Press(519,EKeys::Escape);Press(523,EKeys::M);
 if(F==527)Verify(TEXT("search-back"),!S.Open&&!IsNavigating()&&R.Active);
 Press(528,EKeys::M);Press(532,EKeys::Z);
 if(F==536)TestPoint=Plan.Project(FVector2D(732.,-616.),W,H);
 Press(537,EKeys::LeftMouseButton);
 if(F==541)Verify(TEXT("airfield-travel"),!R.Active&&!bMap&&FMath::Abs(GetActorLocation().Y-73200.)<.5);
 Press(542,EKeys::V);
 if(F==546)Verify(TEXT("fall-on-location"),R.Outside()&&R.Airborne&&R.Body.Velocity<0.&&FMath::Abs(R.Pos.X-732.)<.005&&!R.Pos.Equals(R.ReturnPos,.002));
 Press(547,EKeys::F8);
 if(F==551)Verify(TEXT("hud-off"),!Info);
 Press(552,EKeys::Escape);
 if(F==556)Verify(TEXT("esc-without-hud"),S.Open);
 Click(557,99,407);Click(561,233,130);Press(565,EKeys::Right);Click(569,371,128);
 Click(573,426.5,RowY(Fov));Click(577,544,135);Click(581,426.5,RowY(Volume));Click(585,657,RowY(Mute));
 Press(589,EKeys::Escape);
 if(F==594){
    Verify(TEXT("saved"),!S.Open&&S.V[Minute]==360&&S.V[Walking]==35&&S.V[Volume]==50&&S.V[Fov]==82&&R.Muted&&!S.WriteFailed);
    FSettings Copy;
    Copy.Read(OptionsOut/TEXT("TestPreferences.ini"));
    bool Equal=true;
    for(int32 I=0;I<Count;++I)if(Copy.V[I]!=S.V[I])Equal=false;
    Verify(TEXT("save-all"),Equal);
 }
 Press(591,EKeys::One);Press(595,EKeys::M);Press(599,EKeys::Tab);
 NavClick(603,100,143+34.8*2+14);
 if(F==607)Verify(TEXT("inside-click"),Shot==113&&R.Active&&!IsNavigating()&&R.Floors[R.Here].City==TEXT("T2"));
 Press(608,EKeys::M);Press(612,EKeys::Tab);
 Press(616,EKeys::Right);Press(620,EKeys::Enter);
 if(F==624)Verify(TEXT("inside-keys"),Shot==139&&R.Active&&!IsNavigating()&&!PC->bShowMouseCursor);
 Press(625,EKeys::SpaceBar);
 if(F==632){Verify(TEXT("scenic-jump"),R.Airborne&&R.JumpHeight>.1);PreviousHeight=R.JumpHeight;}
 Press(633,EKeys::Escape);
 if(F==637)PreviousHeight=R.JumpHeight;
 if(F==645)Verify(TEXT("jump-paused"),S.Open&&R.Airborne&&FMath::IsNearlyEqual(R.JumpHeight,PreviousHeight,.00001));
 Press(646,EKeys::Escape);Press(651,EKeys::V);
 if(F==655)Verify(TEXT("airborne-flight"),!S.Open&&!R.Active&&!R.Airborne);
 Press(656,EKeys::V);
 if(F==691){
    Verify(TEXT("scenic-land"),R.Indoors()&&R.Floors[R.Here].Contains(R.Pos)&&!R.Airborne);
    Finish();
 }
}
