#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/HUD.h"
#include "AtlasPreferences.h"
#include "AtlasFly.generated.h"

namespace Passenger {struct FWalk;}
class UCameraComponent;
class UDirectionalLightComponent;
class USkyLightComponent;
class UExponentialHeightFogComponent;
class UMaterialInstanceDynamic;
class UTexture2D;

struct FAtlasPlan
{
 FVector2D Mid = FVector2D(670.,-240.);
 FVector2D Cursor, First, Second;
 double Span=7550.;
 int32 Ruler=0;
 bool Hover=false;
 void Clamp();
 void Snap(double maxMeters);
 void TestRuler();
 static FVector2D Bounds(double W,double H);
 FVector2D Inverse(FVector2D Point, double W,double H) const;
 FVector2D Project(FVector2D Point, double W,double H) const;
};

UCLASS()
class PVGATLAS_API AAtlasFly : public APawn
{
 GENERATED_BODY()
public:
 AAtlasFly();
 virtual void BeginPlay() override;
 virtual void EndPlay(const EEndPlayReason::Type Reason) override;
 AtlasPrefs::FSettings Prefs;
 float LampFactor=1.f,Darkness=0.f,LiveFPS=0.f;
 int32 HoverNav=-1;
 bool IsNavigating() const;
 void Navigation(APlayerController* PC,int32 Mode);
 bool InputNavigation(APlayerController* PC,float Dt);
 int32 NavHit(FVector2D P)const;
 void SwitchTravel(APlayerController* PC);
 void Settings(APlayerController* PC,bool Open);
 void SettingsInput(APlayerController* PC,float Dt);
 void SetOption(int32 Key,int32 Value);
 void ApplyOptions();
 void AdvanceClock(float Dt);
 void LoadOptions();
 void SetClock(int32 Minute);
 void SaveOptions();
 void LookInput(APlayerController* PC,float& X,float& Y);
 bool OptionsTest=false,ReloadTest=false;
 FString OptionsOut;
 void TestOptions(APlayerController* PC);
 int32 IgnoreMouse=0;
 float Lens=84.f;
 bool FlightNearby=false;
 virtual void Tick(float DeltaSeconds) override;
 UPROPERTY(VisibleAnywhere) TObjectPtr<UCameraComponent> Optics;
 int32 Shot=0;
 int32 LightMode=0;
 bool Info=true,bMap=false,bAutoTour=false;
 TSharedPtr<Passenger::FWalk> Walk;
 friend struct Passenger::FWalk;
 float Speed=105.f;
 float Welcome=19.f;
 float LabelTime=0.f;
 int32 HideFrames=0;
 bool Performance=false;
 UPROPERTY() TObjectPtr<UTexture2D> PlanTexture;
 FAtlasPlan Plan;
 void ToggleMap(APlayerController* PC,bool On);
 void HandleMap(APlayerController* PC,float Dt);
 bool bDirectory=false,bIndoorGallery=false;
 int32 ViewCount()const;
 int32 ViewRows()const{return bIndoorGallery?17:16;}
 int32 ViewCols()const{return bIndoorGallery?3:4;}
 float ViewHeight()const{return bIndoorGallery?34.8f:37.f;}
 float ViewWidth()const{return bIndoorGallery?410.f:308.f;}
 int32 Selection=0,HoverItem=-1;
 FVector2D LastPointer=FVector2D(-99.,-99.);
 void ToggleDirectory(APlayerController* PC,bool On);
 void HandleDirectory(APlayerController* PC);
 int32 DirectoryId(int32 Index)const;
 FString DirectoryTitle(int32 Index)const;
 static float UiScale(float W,float H);
 static FVector2D DirectoryOrigin(float W,float H);
 bool SelfTest=false;
 bool BoardTest=false;
 bool TestAir(APlayerController* PC);
 bool MetroTest=false;
 bool TestMetro(APlayerController* PC);
 FString MetroLabel;
 int32 MetroStages=0,MetroTrain=0,MetroBad=0,MetroGoal=-1;
 double MetroFloor=0.,MetroRoll=0.;
 bool GroundTest=false;
 bool TestGround(APlayerController* PC);
 bool WalkTest=false;
 FString WalkOut;
 int32 WalkGoal=-1,WalkCorner=0,WalkDoor=-1,WalkPause=0,WalkPhase=0,WalkShots=0;
 double WalkMetres=0.;
 TArray<FVector2D> Course;
 bool TestWalking(APlayerController* PC);
 int32 TestFrame=0,TestErrors=0;
 FVector2D TestPoint=FVector2D::ZeroVector;
 bool ReadPointer(APlayerController* PC,float& X,float& Y) const;
 void TestStep(APlayerController* PC);
 FString Place;
private:
 void Go(int32 Id);
 void Grade(int32 Mode);
 void CaptureStep();
 void Animate(float Dt);
 void VisitPoint(FVector2D Target);
 void VisitGround(FVector2D Target,double Heading);
 void VisitRunway();
 int32 NextPavement=0;
 void Quality(bool Fast);
 int32 CycleStrip=0;
 float TourTime=0.f;
 int32 LastTour=-1;
 TArray<int32> Sequence;
 FString Dir;
 FString Pending;
 int32 CaptureIndex=0;
 int32 Hold=0;
 int32 Settle=46;
 int32 InsideCascades=3;
 float InsideRange=265.f;
 double PreviousFrame=0.;
 TArray<float> Samples;
 int32 FilmFrames=0;
 int32 StepHold=2;
 int32 FilmStart=0;
 int32 FilmEnd=0;
 bool bCapture=false;
 bool bWait=false;
 double Pitch=0,Yaw=0;
 FVector Motion=FVector::ZeroVector;
 UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> Dynamics;
 UPROPERTY() TObjectPtr<UDirectionalLightComponent> Sun;
 UPROPERTY() TObjectPtr<USkyLightComponent> Sky;
 UPROPERTY() TObjectPtr<UExponentialHeightFogComponent> Air;
};

UCLASS()
class PVGATLAS_API AAtlasHud : public AHUD
{
 GENERATED_BODY()
public:
 void PassengerOverlay(AAtlasFly* Cam);
 void OptionsOverlay(AAtlasFly* Cam);
 void AtlasOverlay(AAtlasFly* Cam);
 void NavigationOverlay(AAtlasFly* Cam);
 virtual void DrawHUD() override;
};
