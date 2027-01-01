#include "AtlasFly.h"
#include "Passenger.h"
#include "Camera/CameraComponent.h"
#include "GameFramework/PlayerController.h"
#include "InputKeyEventArgs.h"
#include "InputCoreTypes.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "UnrealClient.h"

namespace Passenger
{
// The reference points were evaluated from the original PVGM files, without
// BVH ordering, material lookup or runtime triangle interpolation.
static bool CheckSurfaceSamples(const FGroundMesh& Mesh,const FString& Path)
{
 TArray<uint8> Data;
 if(!FFileHelper::LoadFileToArray(Data,*Path)||Data.Num()<8||FMemory::Memcmp(Data.GetData(),"PVGT",4))return false;
 const double Begin=FPlatformTime::Seconds();
 int32 At=4,Total=0,Bad=0;
 auto U32=[&](){uint32 Value;FMemory::Memcpy(&Value,Data.GetData()+At,4);At+=4;return Value;};
 uint32 Groups=U32();double Worst=0.;
 TArray<FGroundFace> Faces;
 for(uint32 I=0;I<Groups;++I){
    if(At+8>Data.Num())return false;
    const uint32 Kind=U32(),Size=U32();
    if(Kind>=uint32(EGround::Count)||int64(At)+24LL*Size>Data.Num())return false;
    for(uint32 K=0;K<Size;++K){
       double XYZ[3];FMemory::Memcpy(XYZ,Data.GetData()+At,24);At+=24;
       const V2 P(XYZ[0],XYZ[1]);
       const double Z=XYZ[2];
       Mesh.Gather(P,.01,Z-.005,Z+.005,Faces);
       double Best=1.e6;
       for(const auto& T:Faces){
          double H=0.;
          if(uint32(T.Kind)==Kind&&T.Sample(P,.001,H,true))Best=FMath::Min(Best,FMath::Abs(Z-H));
       }
       if(Best>.001){
          if(Bad<12)UE_LOG(LogTemp,Display,TEXT("PVG_MISS kind=%u point=%.6f,%.6f,%.6f gap=%.6f"),Kind,P.X,P.Y,Z,Best);
          ++Bad;
       }
       ++Total;Worst=FMath::Max(Worst,Best);
    }
 }
 UE_LOG(LogTemp,Display,TEXT("PVG_SURFACE samples=%d errors=%d worst_m=%.8f groups=%u time=%.3fs"),Total,Bad,Worst,Groups,FPlatformTime::Seconds()-Begin);
 return Bad==0&&At==Data.Num()&&Total>10000;
}
}

bool AAtlasFly::TestGround(APlayerController* PC)
{
 using namespace Passenger;
 const int32 F=++TestFrame;
 auto Verify=[&](const TCHAR* Name,bool Good){
    if(!Good)++TestErrors;
    UE_LOG(LogTemp,Display,TEXT("PVG_FOOT %s %s"),Name,Good?TEXT("PASS"):TEXT("FAIL"));
 };
 auto Finish=[&](){
    UE_LOG(LogTemp,Display,TEXT("PVG_COMPLETE failures=%d frames=%d captures=%d"),TestErrors,F,WalkShots);
    FPlatformMisc::RequestExit(false);return true;
 };
 if(!Walk||!Walk->GroundMesh.Ready()||F>1550){Verify(TEXT("ground-data"),false);return Finish();}
 auto& R=*Walk;
 auto Press=[&](int32 I,FKey Key,int32 Duration=2){
    if(F==I||F==I+Duration)PC->InputKey(FInputKeyEventArgs::CreateSimulated(Key,F==I?IE_Pressed:IE_Released,F==I?1.f:0.f));
 };
 auto Snap=[&](const TCHAR* Label){
    if(WalkOut.IsEmpty()||FScreenshotRequest::IsScreenshotRequested())return;
    FScreenshotRequest::RequestScreenshot(WalkOut/(FString(Label)+TEXT(".png")),true,false);++WalkShots;
 };
 auto FlyAt=[&](double X,double Y,double Z,double Heading=91.,double Tilt=-6.){
    Go(0);Yaw=Heading;Pitch=Tilt;Motion=FVector::ZeroVector;Lens=84.;Optics->SetFieldOfView(Lens);
    SetActorLocationAndRotation(FVector(Y,X,Z)*100.,FRotator(Pitch,Yaw,0.));
    Speed=7.f;
 };
 auto SettleAt=[&](double X,double Y,double Z,double Heading=91.,double Tilt=-6.,float Dt=1.f/60.f){
    FlyAt(X,Y,Z,Heading,Tilt);SwitchTravel(PC);
    for(int32 K=0;K<4000&&R.Outside()&&R.Airborne;++K){
       R.Body.FastDrop=Z>125.;
       R.Footstep(*this,V2::ZeroVector,Dt,false);
    }
 };
 auto WalkFor=[&](V2 V,int32 Frames,float Dt=1.f/60.f){
    for(int32 I=0;I<Frames;++I)R.Footstep(*this,V,Dt,V.Size()>4.);
 };
 auto ZNow=[&](){return GetActorLocation().Z*.01-1.645;};
 if(F==10){
    Verify(TEXT("walkplus-start"),R.Indoors()&&Shot==100&&Prefs.V[AtlasPrefs::ClipFree]&&R.Floors.Num()==18);
    FString Probes;
    if(FParse::Value(FCommandLine::Get(),TEXT("AtlasGroundSamples="),Probes))
       Verify(TEXT("raw-model"),CheckSurfaceSamples(R.GroundMesh,Probes));
    struct FCase {const TCHAR* Name;double X,Y,H;EGround Kind;double Min,Max;};
    static const FCase Tests[]={
       {TEXT("17R-35L"),-1460.77,500.,85.,EGround::R17R,.044,.046},
       {TEXT("17L-35R"),-1000.31,800.,8700.,EGround::R17L,.044,.046},
       {TEXT("16R-34L"),1259.,-100.,210.,EGround::R16R,.044,.046},
       {TEXT("16L-34R"),1699.55,-98.,38.,EGround::R16L,.044,.046},
       {TEXT("15-33"),3448.92,-1498.,18.,EGround::R15,.044,.046},
       {TEXT("taxi"),-702.2,1753.,12.,EGround::Taxi,.008,.014},
       {TEXT("apron"),-440.,1400.,51.,EGround::Apron,-.005,.002},
       {TEXT("east-apron"),720.,1350.,51.,EGround::Apron,-.005,.002},
       {TEXT("infield"),-1220.,472.,8.,EGround::Grass,-.22,-.11},
       {TEXT("low-flight"),-1220.,472.,.18,EGround::Grass,-.22,-.11},
       {TEXT("below-ground"),-1220.,472.,-40.,EGround::Grass,-.22,-.11},
       {TEXT("lower-road"),-3036.833,5526.457,3.1,EGround::Road,.06,.1},
       {TEXT("upper-road"),-3036.833,5526.457,49.,EGround::Road,6.,6.43},
       {TEXT("frontage"),-89.,1449.,16.,EGround::Road,11.95,12.18},
       {TEXT("ramp"),87.723,2207.16,4.1,EGround::Road,1.,1.45},
       {TEXT("T1"),-147.,1449.,62.,EGround::T1,35.,37.},
       {TEXT("T1-wing"),-305.,930.,62.,EGround::T1,24.,24.9},
       {TEXT("T2"),410.,1400.,65.,EGround::T2,34.,40.},
       {TEXT("S1"),-284.,-451.,85.,EGround::S1,38.,39.1},
       {TEXT("S2"),564.,-451.,85.,EGround::S2,35.,36.2},
       {TEXT("T3-skin"),346.91,-2526.63,135.,EGround::T3,42.,44.},
       {TEXT("aircraft"),-383.3357,1370.3814,85.,EGround::Plane,4.,16.},
       {TEXT("canal"),6600.,-5800.,45.,EGround::Water,-.091,-.087},
       {TEXT("estuary"),5900.,6100.,45.,EGround::Water,-2.2,-1.5}
    };
    for(const auto& K:Tests){
       SettleAt(K.X,K.Y,K.H,37.,-11.,.067f);
       const double Alt=ZNow();
       UE_LOG(LogTemp,Display,TEXT("PVG_SITE %s tag=%d z=%.4f xy_error=%.7f"),K.Name,int32(R.Body.Kind),Alt,V2::Distance(R.Pos,{K.X,K.Y}));
       Verify(K.Name,R.Outside()&&!R.Airborne&&R.Body.Kind==K.Kind&&Alt>=K.Min&&Alt<=K.Max&&
           R.Pos.Equals({K.X,K.Y},.00001)&&GetActorRotation().Equals(FRotator(-11.,37.,0.),.01));
    }
    // Acceleration, edge loss and low frame-rate tests run against the actual
    // pawn. These loops advance the controller without depending on GPU speed.
    FlyAt(-440.,1400.,27.);SwitchTravel(PC);
    WalkFor(V2::ZeroVector,30);
    Verify(TEXT("gravity"),R.Airborne&&FMath::Abs(R.Body.Velocity+4.905)<.001&&FMath::Abs(GetActorLocation().Z*.01-25.77375)<.001);
    WalkFor(V2::ZeroVector,150);
    Verify(TEXT("rest-height"),!R.Airborne&&FMath::Abs(ZNow()-.001)<.002);
    SettleAt(-147.,1449.,62.);
    const double H0=ZNow();
    WalkFor(V2(3.4,0.),248);
    UE_LOG(LogTemp,Display,TEXT("PVG_DYNAMICS T1 x=%.3f z0=%.3f z1=%.3f"),R.Pos.X,H0,ZNow());
    Verify(TEXT("curved-roof"),R.Outside()&&!R.Airborne&&R.Pos.X> -134.&&ZNow()<H0-.3&&R.Body.Kind==EGround::T1);
    R.Jump();WalkFor(V2(2.,0.),66);
    Verify(TEXT("roof-jump"),R.Outside()&&!R.Airborne&&R.Body.Kind==EGround::T1&&R.Pos.X> -133.);
    SettleAt(-305.,722.6,60.);
    WalkFor(V2(0.,-4.),52);
    Verify(TEXT("eave-fall"),R.Outside()&&R.Airborne&&R.Body.Velocity<0.&&ZNow()>17.);
    WalkFor(V2(0.,-4.),180);
    Verify(TEXT("eave-land"),R.Outside()&&!R.Airborne&&ZNow()<10.&&R.Pos.Y<714.);
    SettleAt(-90.,1449.,16.);
    WalkFor(V2(20.,0.),28,.083f);
    const double Barrier=R.Pos.X;
    UE_LOG(LogTemp,Display,TEXT("PVG_DYNAMICS curb x=%.4f y=%.4f z=%.4f"),Barrier,R.Pos.Y,ZNow());
    Verify(TEXT("railing-at-speed"),R.Outside()&&Barrier< -69.18&&Barrier> -75.&&ZNow()>11.);
    WalkFor(V2(8.,4.),50);
    Verify(TEXT("rail-slide"),R.Pos.Y>1451.&&R.Pos.X< -69.);
    SettleAt(-336.,925.,2.8);
    WalkFor(V2(20.,0.),40,.083f);
    UE_LOG(LogTemp,Display,TEXT("PVG_DYNAMICS facade x=%.4f z=%.4f"),R.Pos.X,ZNow());
    Verify(TEXT("terminal-wall"),R.Outside()&&R.Pos.X< -322.&&R.Pos.X> -336.&&ZNow()<1.);
    SettleAt(-1000.31,800.,4.);
    WalkFor(V2(8.5,0.),170);
    Verify(TEXT("pavement-walk"),R.Outside()&&R.Body.Kind==EGround::R17L&&!R.Airborne&&R.Pos.X> -978.);
    WalkFor(V2(8.5,0.),130);
    Verify(TEXT("pavement-edge"),R.Outside()&&R.Body.Kind!=EGround::R17L&&!R.Airborne&&R.Pos.X> -960.);
    // Real, opposed departure openings. Advance through the public mask, the
    // kerb tiles and the vehicle deck, then back to the same floor.
    int32 Entries=0,Bad=0;
    for(const auto& S:R.Spots){
       if(S.Kind!=TEXT("door"))continue;
       ++Entries;
       Go(S.Shot);
       const double Side=S.Pos.X<0.?1.:-1.;
       const V2 Out(Side*3.4,0.);
       WalkFor(Out,88);
       const V2 At=R.Pos;
       const bool Good=R.Outside()&&!R.Airborne&&(R.Pos.X-S.Pos.X)*Side>4.25&&ZNow()>11.8;
       WalkFor(-Out,140);
       if(!Good||!R.Indoors()||R.Here!=S.Floor||!R.Floors[S.Floor].Contains(R.Pos)){
          ++Bad;
          UE_LOG(LogTemp,Display,TEXT("PVG_DOOR %s failed outside=%.3f,%.3f inside=%.3f,%.3f floor=%d z=%.4f tag=%d contains=%d"),*S.Key,At.X,At.Y,R.Pos.X,R.Pos.Y,R.Here,ZNow(),int32(R.Body.Kind),int32(R.Floors[S.Floor].Contains(R.Pos)));
       }
    }
    UE_LOG(LogTemp,Display,TEXT("PVG_DOOR doors=%d failures=%d"),Entries,Bad);
    Verify(TEXT("door-roundtrips"),Entries==24&&!Bad);
    // Every aerial viewpoint, including cameras very near the apron, may be
    // dropped straight down. None should be redirected to an indoor default.
    int32 Faults=0;
    for(int32 I=0;I<64;++I){
       Go(I);
       const FVector Eye=GetActorLocation()*.01;
       SettleAt(Eye.Y,Eye.X,Eye.Z,37.,-9.,.071f);
       if(!R.Active||R.Airborne||!R.Pos.Equals({Eye.Y,Eye.X},.0001)||ZNow()< -12.5||ZNow()>110.)++Faults;
    }
    UE_LOG(LogTemp,Display,TEXT("PVG_DYNAMICS viewpoints=64 failures=%d"),Faults);
    Verify(TEXT("viewpoint-drops"),!Faults);
    // Fixed-obstacle headroom using the same solver, with no scenery edits.
    TArray<FGroundFace> Overhead={{{-4.,-4.,2.09},{5.,-3.,2.09},{0.,5.,2.09},EGround::Bridge}};
    Verify(TEXT("ceiling-query"),FMath::Abs(FGroundMesh::Ceiling(Overhead,V2::ZeroVector,1.78)-2.09)<.001);
    FlyAt(-1000.25,2674.,9.,180.,-4.);
 }
 // Tick these with simulated UE input. The platform's keyboard and pointer
 // remain untouched. Snapshots use actual frames from the active game.
 Press(14,EKeys::V);
 if(F==25)Verify(TEXT("V-drop"),R.Outside()&&R.Airborne&&R.Body.Velocity<-.8&&ZNow()>6.);
 if(F==96){
    Verify(TEXT("V-ground"),R.Outside()&&!R.Airborne&&R.Pos.Equals(V2(-1000.25,2674.),.001)&&FMath::Abs(ZNow()-.045)<.002);
    Snap(TEXT("01_Runway"));
 }
 Press(100,EKeys::W,95);Press(147,EKeys::LeftShift,43);
 Press(112,EKeys::SpaceBar);Press(121,EKeys::SpaceBar);
 if(F==136){
    UE_LOG(LogTemp,Display,TEXT("PVG_DYNAMICS jump=%.5f speed=%.4f"),R.JumpHeight,R.Speed);
    Verify(TEXT("space-single"),R.Airborne&&R.JumpHeight>.73&&R.JumpHeight<.75);
    Snap(TEXT("02_Jump"));
 }
 if(F==174)Verify(TEXT("W-sprint"),!R.Airborne&&R.Pos.Y<2670.&&R.Speed>8.&&R.FootNo>=2);
 Press(205,EKeys::R);
 if(F==209)Verify(TEXT("R-anchor"),R.Pos.Equals({-1000.25,2674.},.002)&&R.Outside());
 Press(211,EKeys::V);Press(216,EKeys::Q,25);
 if(F==244)Verify(TEXT("noclip-through-ground"),!R.Active&&GetActorLocation().Z< -200.);
 Press(245,EKeys::V);
 if(F==251)Verify(TEXT("recover-same-xy"),R.Outside()&&!R.Airborne&&R.Body.Kind==EGround::R17L&&R.Pos.Equals({-1000.25,2674.},.002));
 Press(252,EKeys::M);
 if(F==257)Verify(TEXT("M-exterior"),bMap&&!R.Map&&PC->bShowMouseCursor);
 Press(258,EKeys::Escape);Press(262,EKeys::H);
 if(F==268){Verify(TEXT("H-exterior"),R.Help&&!IsNavigating());Snap(TEXT("03_Controls"));}
 Press(270,EKeys::H);
 Press(274,EKeys::One);
 if(F==279)Verify(TEXT("indoor-return"),R.Indoors()&&Shot==100);
 Press(280,EKeys::V);Press(283,EKeys::E,50);Press(283,EKeys::LeftShift,50);
 if(F==341)Verify(TEXT("up-through-T1"),!R.Active&&GetActorLocation().Z>4800.);
 Press(342,EKeys::V);
 if(F==353)Verify(TEXT("over-T1"),R.Outside()&&R.Airborne&&R.Pos.Equals(R.ReturnPos,.001));
 Press(356,EKeys::Escape);
 static double Paused=0.;
 if(F==362)Paused=ZNow();
 if(F==375)Verify(TEXT("pause-fall"),Prefs.Open&&R.Airborne&&FMath::Abs(Paused-ZNow())<.00001);
 Press(376,EKeys::Escape);
 Press(382,EKeys::Q,77);
 if(F==463){
    Verify(TEXT("roof-no-teleport"),R.Outside()&&!R.Airborne&&R.Body.Kind==EGround::T1&&ZNow()>24.&&R.Pos.Equals(R.ReturnPos,.001));
    Snap(TEXT("04_RoofV"));
 }
 Press(466,EKeys::SpaceBar);Press(479,EKeys::V);
 if(F==484)Verify(TEXT("midjump-takeoff"),!R.Active&&!R.Airborne&&ZNow()>24.);
 Press(487,EKeys::V);
 if(F==520)Verify(TEXT("midjump-drop"),R.Outside()&&!R.Airborne&&R.Body.Kind==EGround::T1);
 Press(522,EKeys::F3);Press(527,EKeys::G);Press(531,EKeys::One);Press(535,EKeys::Seven);Press(539,EKeys::One);
 Press(543,EKeys::Enter);
 if(F==548)Verify(TEXT("search-from-roof"),R.Indoors()&&R.Spots[R.Current].Key==TEXT("S2_G171"));
 Press(549,EKeys::LeftShift,28);
 for(int32 I=0;I<5;++I){
    Press(550+5*I,EKeys::B);
    if(F==554+5*I)Verify(TEXT("runway-shortcut"),R.Outside()&&!R.Airborne&&int32(R.Body.Kind)==4+I);
 }
 Press(578,EKeys::M);
 if(F==583){
    int32 W,H;PC->GetViewportSize(W,H);
    TestPoint=Plan.Project({-145.,1449.},W,H);
 }
 Press(584,EKeys::LeftShift,5);Press(585,EKeys::LeftMouseButton);
 if(F==590)Verify(TEXT("map-ground"),R.Outside()&&!R.Airborne&&R.Pos.Equals({-145.,1449.},.01)&&R.Body.Kind==EGround::T1&&!IsNavigating());
 if(F>=592){
    struct FView {const TCHAR* Name;double X,Y,H,Yaw,Tilt;int32 Minute;};
    static const FView Views[]={
       {TEXT("05_Taxi"),-702.2,1753.,12.,172.,-4.,990},
       {TEXT("06_Apron"),-423.,1392.,14.,119.,3.,970},
       {TEXT("07_Road"),-89.,1449.,16.,-150.,0.,1040},
       {TEXT("08_Grass"),-1220.,472.,8.,91.,-4.,987},
       {TEXT("09_T1"),-153.,1450.,86.,102.,-8.,1005},
       {TEXT("10_T2"),410.,1400.,74.,-73.,-10.,968},
       {TEXT("11_S1"),-284.,-451.,62.,64.,-8.,1025},
       {TEXT("12_S2"),564.,-451.,65.,-47.,-8.,970},
       {TEXT("13_Bridge"),87.723,2207.16,37.,167.,-6.,975},
       {TEXT("14_Under"),-3036.833,5526.457,3.1,7.,0.,780},
       {TEXT("15_T1Pier"),-330.,1376.,56.,-97.,-14.,998},
       {TEXT("16_ApronNight"),-424.,1383.,52.,109.,1.,1198}
    };
    const int32 I=(F-592)/26,TickInView=(F-592)%26;
    if(WalkOut.IsEmpty()||I>=UE_ARRAY_COUNT(Views)){
       if(!FScreenshotRequest::IsScreenshotRequested())return Finish();
       return true;
    }
    const auto& V=Views[I];
    if(TickInView==0){
       SetClock(V.Minute);
       SettleAt(V.X,V.Y,V.H,V.Yaw,V.Tilt);
       R.ToastAge=0.;R.Invite=0.;
    }
    if(TickInView==24)Snap(V.Name);
 }
 return false;
}
