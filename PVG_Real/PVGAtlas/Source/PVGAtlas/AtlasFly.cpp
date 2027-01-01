#include "AtlasFly.h"
#include "Passenger.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Engine/StaticMesh.h"
#include "Camera/PlayerCameraManager.h"
#include "Camera/CameraComponent.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerInput.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Engine/Texture2D.h"
#include "HAL/IConsoleManager.h"
#include "Engine/Engine.h"
#include "Engine/Font.h"
#include "Engine/World.h"
#include "Engine/StaticMeshActor.h"
#include "EngineUtils.h"
#include "Misc/FileHelper.h"
#include "Misc/CommandLine.h"
#include "Misc/Paths.h"
#include "HAL/FileManager.h"
#include "UnrealClient.h"
#include "InputCoreTypes.h"
#if WITH_EDITOR
#include "ShaderCompiler.h"
#endif

namespace Pvg {
struct View {const TCHAR* Title; FVector Eye,Focus; float Field;};
static FVector P(double x,double y,double z){return FVector(y*100.,x*100.,z*100.);}
static const View Views[]={
 {TEXT("航站区全景"),P(-1125,-2520,1450),P(110,210,5),57},
 {TEXT("五条跑道"),P(-850,-3630,5480),P(1045,-757,0),69},
 {TEXT("T1  一号航站楼"),P(-802,803,313),P(-219,1305,13),63},
 {TEXT("T2  二号航站楼"),P(1113,765,264),P(545,1366,22),63},
 {TEXT("S1  西卫星厅"),P(-820,-1094,358),P(-199,-478,12),59},
 {TEXT("S2  东卫星厅"),P(1128,-1094,350),P(451,-465,12),59},
 {TEXT("综合交通中心"),P(96,2315,259),P(135,1370,15),53},
 {TEXT("南侧停机坪"),P(-542,-555,38),P(-321,-692,10),54},
 {TEXT("17L / 35R  北端"),P(-1104,3155,95),P(-998,2250,0),49},
 {TEXT("卫星厅全景"),P(135,-1490,1095),P(140,-556,8),60},
 {TEXT("机场俯视"),P(780,-194,4790),P(780,-192,0),104},
 {TEXT("T1  近机位"),P(-538,1541,38),P(-329,1380,13),60},
 {TEXT("T2  登机桥"),P(788,1243,22),P(610,1390,12),57},
 {TEXT("T2  楼前高架"),P(277,1796,51),P(361,1543,17),64},
 {TEXT("远机位"),P(-2210,2075,257),P(-1385,818,0),61},
 {TEXT("15 / 33  沿海跑道"),P(3150,-3780,370),P(3420,-1844,0),46},
 {TEXT("T1  西指廊"),P(-501,796,9),P(-331,934,9),57},
 {TEXT("迎宾大道"),P(137,3163,666),P(135,1027,20),55},
 {TEXT("西塔台"),P(-306,535,102),P(-122,471,66),45},
 {TEXT("T2  主楼天窗"),P(239,1321,58),P(364,1365,19),63},
 {TEXT("卫星厅连接廊"),P(107,-114,64),P(156,-445,14),58},
 {TEXT("西侧滑行道"),P(-1300,-1385,318),P(-702,-400,0),60},
 {TEXT("机场北侧全景"),P(-2350,3750,1820),P(440,232,0),67},
 {TEXT("近海方向"),P(4780,-2970,1290),P(563,644,5),63},
 {TEXT("T3  在建区域"),P(1430,-3140,389),P(128,-2360,20),61},
 {TEXT("航站区俯视"),P(-67,584,2440),P(140,584,0),73},
 {TEXT("T1  16 号机位"),P(-338,1385,14.8),P(-362,1374,5.6),71},
 {TEXT("T1  17 号机位"),P(-338,1267,3.4),P(-360,1297,4.7),59},
 {TEXT("T2  73 号机位"),P(626.5,1416,18.8),P(651,1437,6.5),65},
 {TEXT("S1  121 号机位"),P(-423,-718,18.5),P(-380,-660,6.4),66},
 {TEXT("S2  169 号机位"),P(718,-564,16.7),P(631,-525,8.5),52},
 {TEXT("S1  三角屋盖"),P(-498,-609,114.),P(-234,-432,17.),66},
 {TEXT("T1  出发层"),P(-95.1,1502,14.26),P(-101,1461,16.63),72},
 {TEXT("T2  出发层"),P(346.91,1304,15.36),P(350.82,1341,16.48),71},
 {TEXT("磁浮与地铁站"),P(169,2153,40),P(126,1937,5),49},
 {TEXT("西货运区"),P(-1552,1476,153),P(-1874,562,8),57},
 {TEXT("东侧机坪"),P(2201,-1941,215),P(2045,-1569,5),57},
 {TEXT("卫星厅南侧"),P(2048,-1967,867),P(165,-117,5),58},
 {TEXT("17R / 35L  西跑道"),P(-1560,2766,108),P(-1442,1703,3),45},
 {TEXT("16R / 34L  东跑道"),P(1194,-2557,125),P(1260,-1208,4),48},
 {TEXT("16L / 34R  东跑道"),P(1824,2423,120),P(1699,1012,3),48},
 {TEXT("15 / 33  北端"),P(3385,661,91),P(3431,-683,2),47},
 {TEXT("西侧滑行道近景"),P(-702.2,1753,8.6),P(-688,1604,4.5),63},
 {TEXT("航站区北侧立交"),P(276,2626,96),P(94,2095,9),65},
 {TEXT("T1  迎宾广场"),P(-54,1731,53),P(-134,1579,17),66},
 {TEXT("T2  迎宾广场"),P(289,1048,48),P(400,1267,19),68},
 {TEXT("磁浮列车"),P(145,2085,19),P(121,2042,10),57},
 {TEXT("T2  南指廊"),P(641,526,38),P(589,837,18),64},
 {TEXT("东塔台与海岸"),P(2336,-643,106),P(2490,-524,61),62},
 {TEXT("S2  三角屋盖"),P(789,-322,118),P(509,-457,21),61},
 {TEXT("T1  近机位南侧"),P(-521,1144,27),P(-314,1491,11),54},
 {TEXT("S1  北侧机坪"),P(-157,179,81),P(-303,-162,17),58},
 {TEXT("T2  东侧机坪"),P(804,2016,68),P(580,1670,12),55},
 {TEXT("进场高架"),P(36,2870,29),P(90,2091,12),51},
 {TEXT("S1  南端"),P(-417,-1110,66),P(-310,-796,13),49},
 {TEXT("S2  东侧登机廊"),P(798,-390,41),P(592,-648,12),52},
 {TEXT("西南远机坪"),P(-1100,-3060,231),P(-705,-2554,4),53},
 {TEXT("东远机坪"),P(2365,-2005,172),P(2073,-1628,8),53},
 {TEXT("西货运北侧机坪"),P(-1589,3169,186),P(-1822,2580,10),48},
 {TEXT("卫星厅中央机坪"),P(116,-21,123),P(143,-404,17),65},
 {TEXT("申嘉湖高速"),P(-1183,-4436,282),P(-425,-3715,10),56},
 {TEXT("北侧进场道路"),P(-204,3950,243),P(143,3064,2),57},
 {TEXT("交通中心南广场"),P(200,802,129),P(139,1132,14),60},
 {TEXT("S2  近机位地面"),P(204,-327,4.1),P(177,-353,5.2),60}
};
static const int32 Num=UE_ARRAY_COUNT(Views);
static_assert(Num==64);
static constexpr int32 Gallery[]={
   0,1,10,22,23,25,37,38,8,39,40,41,15,21,42,14,
   2,11,16,26,27,44,50,32,3,12,19,28,45,47,52,33,
   9,20,59,4,29,31,51,54,5,30,49,55,63,7,56,57,
   6,13,17,34,43,46,53,60,61,62,18,48,35,58,36,24
};
static_assert([](){bool seen[Num]={};for(int i:Gallery){if(i<0||i>=Num||seen[i])return false;seen[i]=true;}return UE_ARRAY_COUNT(Gallery)==Num;}());
static const int32 Visits[]={0,1,8,42,2,50,26,44,32,43,46,13,33,3,28,47,9,4,31,54,59,5,30,55,37,56,24,60,15,22};
static const FKey JumpKeys[]={EKeys::One,EKeys::Two,EKeys::Three,EKeys::Four,EKeys::Five,EKeys::Six,EKeys::Seven,EKeys::Eight,EKeys::Nine,EKeys::Zero};
}

int32 AAtlasFly::ViewCount()const{return bIndoorGallery&&Walk?Walk->PhotoViews.Num():Pvg::Num;}
int32 AAtlasFly::DirectoryId(int32 Index)const{
 if(bIndoorGallery&&Walk&&Walk->PhotoViews.IsValidIndex(Index))return Walk->Spots[Walk->PhotoViews[Index]].Shot;
 return Pvg::Gallery[FMath::Clamp(Index,0,Pvg::Num-1)];
}
FString AAtlasFly::DirectoryTitle(int32 Index)const{
 if(bIndoorGallery&&Walk&&Walk->PhotoViews.IsValidIndex(Index)){
    const int32 Id=Walk->PhotoViews[Index];
    const auto& D=Walk->Spots[Id];
    FString Name=D.Name;
    if(Name.StartsWith(TEXT("T1 · "))||Name.StartsWith(TEXT("T2 · ")))Name.RightChopInline(5);
    if(D.Shot>=120&&D.Shot<=125){
       static const TCHAR* Side[]={TEXT("中段"),TEXT("南段"),TEXT("北端"),TEXT("中段"),TEXT("北段"),TEXT("南端")};
       Name+=TEXT(" · ");Name+=Side[D.Shot-120];
    }
    return Walk->MenuTags[Id]+TEXT("     ")+Name;
 }
 return Pvg::Views[DirectoryId(Index)].Title;
}
AAtlasFly::AAtlasFly(){
 PrimaryActorTick.bCanEverTick=true;
 PrimaryActorTick.TickGroup=TG_PrePhysics;
 SetActorEnableCollision(false);
 Optics=CreateDefaultSubobject<UCameraComponent>(TEXT("AtlasCamera"));
 RootComponent=Optics;
 Optics->bUsePawnControlRotation=false;
 Optics->bConstrainAspectRatio=false;
}
void AAtlasFly::BeginPlay(){
 Super::BeginPlay();
 auto* PC=UGameplayStatics::GetPlayerController(this,0);
 if(PC){PC->bShowMouseCursor=false;PC->SetInputMode(FInputModeGameOnly());}
 TMap<UMaterialInterface*,UMaterialInstanceDynamic*> Shared;
 int32 MeshCount=0,Instances=0;
 for(TActorIterator<AActor> It(GetWorld());It;++It){
   if(auto* C=It->FindComponentByClass<UDirectionalLightComponent>()) Sun=C;
   if(auto* C=It->FindComponentByClass<USkyLightComponent>()) Sky=C;
   if(auto* C=It->FindComponentByClass<UExponentialHeightFogComponent>()) Air=C;
   auto* C=It->FindComponentByClass<UStaticMeshComponent>();
   if(!C || !C->GetStaticMesh() || !C->GetStaticMesh()->GetPathName().StartsWith(TEXT("/Game/Atlas/Geometry/"))) continue;
   ++MeshCount;
   if(auto* IS=Cast<UInstancedStaticMeshComponent>(C))Instances+=IS->GetInstanceCount();
   UMaterialInterface* Mat=C->GetMaterial(0);
   if(!Mat)continue;
   auto*& MID=Shared.FindOrAdd(Mat);
   if(!MID){MID=UMaterialInstanceDynamic::Create(Mat,this);Dynamics.Add(MID);}
   C->SetMaterial(0,MID);
 }
 UE_LOG(LogTemp,Display,TEXT("PVG_ATLAS Runtime meshes=%d instances=%d materials=%d sun=%d sky=%d"),MeshCount,Instances,Dynamics.Num(),Sun!=nullptr,Sky!=nullptr);
 Walk=MakeShared<Passenger::FWalk>();
 FParse::Value(FCommandLine::Get(),TEXT("AtlasSunMetres="),InsideRange);
 FParse::Value(FCommandLine::Get(),TEXT("AtlasSunSteps="),InsideCascades);
 InsideRange=FMath::Clamp(InsideRange,30.f,1800.f);
 InsideCascades=FMath::Clamp(InsideCascades,1,5);
 if(!Walk->Read(*this))Walk.Reset();
 int32 Start=(Walk&&!FParse::Param(FCommandLine::Get(),TEXT("AtlasSelfTest"))&&!FParse::Param(FCommandLine::Get(),TEXT("AtlasTour")))?100:0;
 FParse::Value(FCommandLine::Get(),TEXT("AtlasStart="),Start);
 FParse::Value(FCommandLine::Get(),TEXT("AtlasSettle="),Settle);
 FParse::Value(FCommandLine::Get(),TEXT("AtlasFilm="),FilmFrames);
 FParse::Value(FCommandLine::Get(),TEXT("AtlasStep="),StepHold);
 StepHold=FMath::Clamp(StepHold,1,60);
 FParse::Value(FCommandLine::Get(),TEXT("AtlasFirst="),FilmStart);
 FParse::Value(FCommandLine::Get(),TEXT("AtlasLast="),FilmEnd);
 if(FilmEnd<=0 || FilmEnd>FilmFrames)FilmEnd=FilmFrames;
 PlanTexture=LoadObject<UTexture2D>(nullptr,TEXT("/Game/Atlas/Display/PVG_Plan.PVG_Plan"));
 UE_LOG(LogTemp,Display,TEXT("PVG_PLAN %d"),PlanTexture?PlanTexture->GetSizeX():0);
 SelfTest=FParse::Param(FCommandLine::Get(),TEXT("AtlasSelfTest"));
 WalkTest=FParse::Param(FCommandLine::Get(),TEXT("AtlasWalkTest"));
 BoardTest=FParse::Param(FCommandLine::Get(),TEXT("AtlasBoardTest"));
 MetroTest=FParse::Param(FCommandLine::Get(),TEXT("AtlasMetroTest"));
 GroundTest=FParse::Param(FCommandLine::Get(),TEXT("AtlasGroundTest"));
 LoadOptions();Go(Start);
 if((WalkTest||GroundTest||MetroTest||BoardTest)&&FParse::Value(FCommandLine::Get(),TEXT("AtlasWalkOut="),WalkOut))
    IFileManager::Get().MakeDirectory(*WalkOut,true);
 bAutoTour=FParse::Param(FCommandLine::Get(),TEXT("AtlasTour"));
 if(FParse::Value(FCommandLine::Get(),TEXT("AtlasOut="),Dir) && !Dir.IsEmpty()){
   bCapture=true; Info=FParse::Param(FCommandLine::Get(),TEXT("AtlasHUD"));
   IFileManager::Get().MakeDirectory(*Dir,true);
   FString Ids;TArray<FString> Chunks;
   FParse::Value(FCommandLine::Get(),TEXT("AtlasViews="),Ids);
   Ids.ParseIntoArray(Chunks,TEXT("+"),true);
   for(auto& Chunk:Chunks)Sequence.Add(FCString::Atoi(*Chunk));
   if(!Sequence.Num())Sequence.Add(Start);
   Go(Sequence[0]);
   bMap=FParse::Param(FCommandLine::Get(),TEXT("AtlasMap"));
   bDirectory=FParse::Param(FCommandLine::Get(),TEXT("AtlasDirectory"));
   if(Walk&&Walk->Active){Walk->Map=bMap;Walk->Menu=bDirectory;bMap=bDirectory=false;Walk->MapFocus=Walk->Pos;}
   int32 ConfigPage;
   if(FParse::Value(FCommandLine::Get(),TEXT("AtlasSettings="),ConfigPage)){
      Prefs.Open=true;Prefs.Page=FMath::Clamp(ConfigPage,0,AtlasPrefs::Pages-1);
   }
   if(FParse::Param(FCommandLine::Get(),TEXT("AtlasIndoorViews"))&&Walk&&!Walk->PhotoViews.IsEmpty()){
      Walk->Menu=Walk->Map=bMap=false;bDirectory=bIndoorGallery=true;
   }
   if(bDirectory)for(int32 i=0;i<ViewCount();i++)if(DirectoryId(i)==Shot)Selection=i;
   if(FParse::Param(FCommandLine::Get(),TEXT("AtlasMeasure"))){
      Plan.TestRuler();
   }
   if(FilmFrames>0){CaptureIndex=FilmStart; TourTime=0;Animate(0);}
 }
}
void AAtlasFly::Go(int32 Id){
 if(Walk&&bCapture&&Id>=6000&&Id<7000){Walk->PeopleShot(*this,Id);return;}
 if(Walk&&bCapture&&Id>=5000&&Id<5140){Walk->BoardShot(*this,Id);return;}
 if(Walk&&Walk->Air.Shown>=0&&!Walk->Active)Walk->Air.Clear();
 if(Walk&&Id>=100&&Walk->Enter(*this,Id))return;
 if(Walk&&Walk->Active)Walk->Leave(*this);
 Shot=FMath::Clamp(Id,0,Pvg::Num-1);const auto& V=Pvg::Views[Shot];
 Place=V.Title;Motion=FVector::ZeroVector;LabelTime=3.2f;
 Speed=(V.Eye.Z>80000.)?105.f:(V.Eye.Z>12500.)?64.f:(V.Eye.Z>4200.)?26.f:(V.Eye.Z>2250.)?13.5f:7.f;
 auto Rot=(V.Focus-V.Eye).Rotation();
 Yaw=Rot.Yaw;Pitch=Rot.Pitch;
 SetActorLocationAndRotation(V.Eye,Rot,false,nullptr,ETeleportType::TeleportPhysics);
 Lens=V.Field;Optics->SetFieldOfView(Prefs.BaseFov(Lens));
 if(auto* C=Cast<APlayerController>(Controller))if(C->PlayerCameraManager)C->PlayerCameraManager->SetGameCameraCutThisFrame();
}
void AAtlasFly::Quality(bool Fast){
 Performance=Fast;
 auto SetC=[](const TCHAR* Var,float Value){
    if(auto* V=IConsoleManager::Get().FindConsoleVariable(Var))V->Set(Value,ECVF_SetByConsole);
 };
 const bool Ultra=Prefs.V[AtlasPrefs::Detail]==2;
 SetC(TEXT("r.ScreenPercentage"),Fast?73.f:Ultra?120.f:100.f);
 SetC(TEXT("r.Shadow.MaxCSMResolution"),Fast?1536.f:Ultra?4096.f:3072.f);
 SetC(TEXT("r.SSR.Quality"),Fast?0.f:Ultra?3.f:2.f);
 SetC(TEXT("r.VolumetricCloud.ViewRaySampleMaxCount"),Fast?48.f:Ultra?160.f:112.f);
}
void AAtlasFly::Animate(float Dt){
 TourTime+=Dt;
 const bool Film=FilmFrames>0;
 const double q=Film ? double(CaptureIndex)/FMath::Max(1,FilmFrames)*Sequence.Num() : double(TourTime)/8.;
 int32 n=FMath::FloorToInt(q);
 const double a=q-n;
 const int32 Id=Film?Sequence[n%Sequence.Num()]:Pvg::Visits[n%UE_ARRAY_COUNT(Pvg::Visits)];
 if(Id!=LastTour){Go(Id);LastTour=Id;}
 if(Walk&&Walk->Active){Walk->RenderFilm(*this,a);return;}
 const auto& V=Pvg::Views[Shot];
 FVector vec=V.Eye-V.Focus;
 const double t=.77*a+.23*(3.-2.*a)*a*a-.5;
 double Rotation=Shot%2==0?12.:-12.;
 double Push=.15;
 FVector Track=FVector::ZeroVector;
 FVector Target=V.Focus;
 switch(Shot){
    case 0: Rotation=9.;Push=.128;Track=Pvg::P(-80,225,-27);break;
    case 1: Rotation=-4.7;Push=.066;Track=Pvg::P(0,75,0);break;
    case 2: Rotation=10.5;Track=Pvg::P(0,78,0);Push=.109;break;
    case 3: Rotation=-9.4;Track=Pvg::P(0,109,0);Push=.111;break;
    case 4: case 5: Rotation=Shot==4?14.:-14.;Push=.095;break;
    case 6: case 17: Rotation=0.;Track=Pvg::P(0,-293,0);Push=.06;break;
    case 8: case 38: case 40: case 41: Rotation=0.;Track=Pvg::P(0,-201,-17);Push=.076;break;
    case 39: case 15: Rotation=0.;Track=Pvg::P(0,256,-18);Push=.084;break;
    case 9: Rotation=0.;Track=Pvg::P(0,29,-15);Push=-.104;break;
    case 25: Rotation=0.;Track=Pvg::P(69,0,0);Push=-.074;break;
    case 10: Rotation=0.;Push=.078;break;
    case 11: case 12: case 50: Rotation=Shot==12?-8.:8.;Track=Pvg::P(0,36,0);Push=.063;break;
    case 18: case 48: Rotation=22.;Push=.067;break;
    case 20: case 59: Rotation=0.;Track=Pvg::P(36,0.,-6.);Push=.10;break;
    case 21: case 35: case 58: Rotation=-4.9;Track=Pvg::P(0.,137.,0.);Push=.072;break;
    case 26: Rotation=12.;Push=.11;break;
    case 27: Rotation=-9.6;Push=.028;Track=Pvg::P(-4.,0.,.2);break;
    case 28: Rotation=12.;Push=-.10;break;
    case 29: case 30: Rotation=Shot==29?10.:-11.;Push=-.042;break;
    case 31: case 49: Rotation=Shot==31?13.:-13.;Track=Pvg::P(0.,29.,-3.);Push=.103;break;
    case 32: case 33: Rotation=0.;Track=Pvg::P(0.,Shot==32?-4.4:4.,0.);Push=0.;break;
    case 34: Rotation=0.;Track=Pvg::P(0,-35,0);Push=.13;break;
    case 43: Rotation=-3.;Track=Pvg::P(0,-72.,0.);Push=.103;break;
    case 44: case 45: Rotation=Shot==44?-8.:8.;Track=Pvg::P(0,0,8.);Push=.12;break;
    case 46: Rotation=4.9;Track=Pvg::P(0,-7.,-1.2);Push=.101;break;
    case 47: case 54: Rotation=1.;Track=Pvg::P(0,64.,5.);Push=.082;break;
    case 53: Rotation=0.;Track=Pvg::P(0,-123.,0.);Push=.02;break;
    case 63: Rotation=0.;Track=Pvg::P(-7.,0.,0.);Push=.029;break;
 }
 const FVector Eye=Target+vec.RotateAngleAxis(t*Rotation,FVector::UpVector)*(1.-Push*t)+Track*t;
 Target+=Track*t*.72;
 const auto Rot=(Target-Eye).Rotation();
 Yaw=Rot.Yaw;Pitch=Rot.Pitch;
 SetActorLocationAndRotation(Eye,Rot);
}
void AAtlasFly::CaptureStep(){
#if WITH_EDITOR
 if(GShaderCompilingManager && GShaderCompilingManager->IsCompiling()){Hold=0;return;}
#endif
 if(bWait){
    if(FScreenshotRequest::IsScreenshotRequested()||!IFileManager::Get().FileExists(*Pending))return;
    UE_LOG(LogTemp,Display,TEXT("PVG_SHOT %d %s"),CaptureIndex,*Pending);
    ++CaptureIndex;bWait=false;Hold=0;
    if(CaptureIndex>=(FilmFrames>0?FilmEnd:Sequence.Num())){
       UE_LOG(LogTemp,Display,TEXT("PVG_SEQUENCE_DONE")); bCapture=false;
       FPlatformMisc::RequestExit(false);return;
    }
    if(FilmFrames>0){
        const int32 Previous=LastTour;
        Animate(0);
        if(Previous==LastTour)Hold=FMath::Max(Settle-StepHold,0);
    }else Go(Sequence[CaptureIndex]);
    return;
 }
 if(!FilmFrames&&Settle>24){
    double Now=FPlatformTime::Seconds();
    if(Hold==0)Samples.Reset();
    if(Hold>=FMath::Max(17,Settle/4))Samples.Add(float((Now-PreviousFrame)*1000.));
    PreviousFrame=Now;
 }
 if(++Hold<Settle)return;
 if(!FilmFrames&&Samples.Num()>3){
    Samples.Sort(); double Total=0.;
    for(float Sample:Samples)Total+=Sample;
    UE_LOG(LogTemp,Display,TEXT("PVG_TIMING shot=%d frames=%d fps=%.2f mean_ms=%.2f p50_ms=%.2f p95_ms=%.2f mode=%d shadow_m=%.1f cascades=%d"),
       Shot,Samples.Num(),1000.*Samples.Num()/FMath::Max(.001,Total),Total/Samples.Num(),Samples[Samples.Num()/2],Samples[(Samples.Num()-1)*95/100],
       int(Performance),Sun?Sun->DynamicShadowDistanceMovableLight*.01:0.,Sun?Sun->DynamicShadowCascades:0);
 }
 Pending=Dir/(FilmFrames>0?FString::Printf(TEXT("Frame_%05d.png"),CaptureIndex):FString::Printf(TEXT("PVG_%02d.png"),Shot));
 FScreenshotRequest::RequestScreenshot(Pending,false,false);
 bWait=true;
}
void AAtlasFly::Tick(float Dt){
 Super::Tick(Dt);
 if(Dt>.0001f)LiveFPS=FMath::FInterpTo(LiveFPS,1.f/Dt,Dt,3.f);
 AdvanceClock(Dt);
 if(Sun){
    const double H=(bAutoTour||bCapture)&&Shot<Pvg::Num?Pvg::Views[Shot].Eye.Z:GetActorLocation().Z;
    float Dist=H<27000?150000.f:H<60000?232000.f:H<115000?345000.f:H<198000?530000.f:H<380000?820000.f:1200000.f;
    const bool Inside=Walk&&(Walk->Indoors()||FlightNearby);
    // Fit the cascades to the room. Restore the original exterior profile in V view.
    if(Inside)Dist=Performance?13200.f:InsideRange*100.f;
    const int32 Splits=Inside?(Performance?2:InsideCascades):5;
    if(Sun->DynamicShadowCascades!=Splits)Sun->SetDynamicShadowCascades(Splits);
    if(FMath::Abs(Sun->DynamicShadowDistanceMovableLight-Dist)>.1f){
       Sun->SetDynamicShadowDistanceMovableLight(Dist);
       Sun->SetCascadeDistributionExponent(H>114000?1.31f:2.1f);
    }
 }
 if(Walk)Walk->UpdateScene(*this,Dt);
 if(bCapture){CaptureStep();return;}
 auto* C=Cast<APlayerController>(Controller);if(!C)return;
 if(SelfTest)TestStep(C);
 if(WalkTest&&TestWalking(C))return;
 if(GroundTest&&TestGround(C))return;
 if(BoardTest&&TestAir(C))return;
 if(MetroTest&&TestMetro(C))return;
 if(OptionsTest)TestOptions(C);
 auto Held=[C](const FKey& K){return C->IsInputKeyDown(K);};
 auto Hit=[C](const FKey& K){return C->WasInputKeyJustPressed(K);};
 if(HideFrames>0)--HideFrames;
 if(Prefs.Open){SettingsInput(C,Dt);return;}
 if(InputNavigation(C,Dt))return;
 if(Walk&&Hit(EKeys::F10)){Walk->QuickFlight(*this,Held(EKeys::LeftShift)||Held(EKeys::RightShift));return;}
 if(Walk&&Hit(EKeys::B)&&(Held(EKeys::LeftShift)||Held(EKeys::RightShift))){VisitRunway();return;}
 if(Walk&&(Hit(EKeys::F4)||Hit(EKeys::F5)||Hit(EKeys::F6)||Hit(EKeys::F7))){
    Walk->ShuttleJourney(*this,Hit(EKeys::F5)||Hit(EKeys::F7),Hit(EKeys::F6)||Hit(EKeys::F7),Held(EKeys::LeftShift)||Held(EKeys::RightShift),
                          Held(EKeys::LeftControl)||Held(EKeys::RightControl));
    return;
 }
 if(Walk&&Walk->Active&&Walk->Input(*this,C,Dt))return;
 LabelTime=FMath::Max(0.f,LabelTime-Dt);
 if(Hit(EKeys::H)){Info=!(Info&&Welcome>0.f);Welcome=Info?1000000.f:0.f;}
 if(Hit(EKeys::F8)){SetOption(AtlasPrefs::Hud,!Info);Welcome=Info?7.f:0.f;}
 if(Hit(EKeys::F)){SetOption(AtlasPrefs::Detail,Performance?1:0);if(Info)Welcome=FMath::Max(Welcome,3.f);}
 if(Hit(EKeys::L)){Grade((LightMode+1)%3);if(Info)Welcome=FMath::Max(Welcome,2.4f);}
 if(Hit(EKeys::B)){
    static const int32 RunwayCams[]={38,8,39,40,41};
    bAutoTour=false;
    Go(RunwayCams[CycleStrip++%5]);
 }
 if(Hit(EKeys::SpaceBar)){bAutoTour=!bAutoTour;TourTime=0.f;LastTour=-1;}
 if(Hit(EKeys::Home)){bAutoTour=false;Go(0);}
 if(Hit(EKeys::Tab)){bAutoTour=false;Go((Shot+(Held(EKeys::LeftShift)?Pvg::Num-1:1))%Pvg::Num);}
 for(int32 i=0;i<10;i++)if(Hit(Pvg::JumpKeys[i])){bAutoTour=false;Go(i+1);}
 Welcome-=Dt;
 float Dx=0,Dy=0;LookInput(C,Dx,Dy);
 float Forward=Held(EKeys::W)-Held(EKeys::S);
 float Right=Held(EKeys::D)-Held(EKeys::A);
 float Up=Held(EKeys::E)-Held(EKeys::Q);
 if(Forward||Right||Up||FMath::Abs(Dx)+FMath::Abs(Dy)>1.f)bAutoTour=false;
 if(bAutoTour){Animate(Dt);return;}
 if(Hit(EKeys::MouseScrollUp))Speed=FMath::Min(650.f,Speed*1.36f);
 if(Info&&(Hit(EKeys::MouseScrollDown)||Hit(EKeys::MouseScrollUp)))Welcome=FMath::Max(Welcome,2.4f);
 if(Hit(EKeys::MouseScrollDown))Speed=FMath::Max(1.5f,Speed/1.36f);
 Yaw=FMath::UnwindDegrees(Yaw+Dx*.11+(Held(EKeys::Right)-Held(EKeys::Left))*61.f*Dt);
 Pitch=FMath::Clamp(Pitch+Dy*.11+(Held(EKeys::Up)-Held(EKeys::Down))*54.f*Dt,-89.95,89.95);
 FRotator View(Pitch,Yaw,0);
 SetActorRotation(View);
 FVector Dir3=View.Vector()*Forward+FRotator(0,Yaw,0).RotateVector(FVector::RightVector)*Right+FVector::UpVector*Up;
 float Rate=Speed*Prefs.ScaleFlight()*((Held(EKeys::LeftShift)||Held(EKeys::RightShift))?4.f:(Held(EKeys::LeftControl)||Held(EKeys::RightControl))?.105f:1.f);
 Motion=FMath::VInterpTo(Motion,Dir3.GetClampedToMaxSize(1.)*Rate*100.,FMath::Min(.08f,Dt),8.);
 FVector Eye=GetActorLocation()+Motion*FMath::Min(Dt,.08f);
 const bool Through=Prefs.V[AtlasPrefs::ClipFree]!=0;
 Eye.Z=FMath::Clamp(Eye.Z,Through?-5200.:160.,870000.);
 Eye.X=FMath::Clamp(Eye.X,-715000.,685000.);
 Eye.Y=FMath::Clamp(Eye.Y,-685000.,685000.);
 if(Walk&&!Through&&Walk->OutsideStep(GetActorLocation(),Eye)){
    Place=TEXT("已到外墙    /    Esc 开启穿墙");LabelTime=1.9f;
 }
 SetActorLocation(Eye);
 float Zoom=Optics->FieldOfView+(Held(EKeys::X)-Held(EKeys::Z))*Dt*33.f;
 Optics->SetFieldOfView(FMath::Clamp(Zoom,16.f,112.f));
 if(Hit(EKeys::F9)){HideFrames=2;FScreenshotRequest::RequestScreenshot(false);}
}
