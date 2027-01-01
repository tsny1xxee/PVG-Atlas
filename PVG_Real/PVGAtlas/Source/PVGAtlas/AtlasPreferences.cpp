#include "AtlasPreferences.h"
#include "AtlasFly.h"
#include "Passenger.h"
#include "Camera/CameraComponent.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/SkyLightComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "HAL/FileManager.h"
#include "HAL/IConsoleManager.h"

namespace AtlasPrefs
{
#define SWITCH_LABELS {TEXT("关"),TEXT("开")}
const FChoice Choices[Count]={
 {TEXT("Minute"),TEXT("场景时间"),0,1439,720,1},
 {TEXT("ClockRate"),TEXT("时间流速"),0,4,0,1,{TEXT("暂停"),TEXT("1×"),TEXT("10×"),TEXT("60×"),TEXT("300×")}},
 {TEXT("Exposure"),TEXT("曝光补偿"),-20,20,0,1},
 {TEXT("Walking"),TEXT("步行速度"),10,80,34,1},
 {TEXT("Flight"),TEXT("飞行速度倍率"),50,400,180,5},
 {TEXT("Sensitivity"),TEXT("鼠标灵敏度"),20,250,100,5},
 {TEXT("Invert"),TEXT("反转鼠标纵轴"),0,1,0,1,SWITCH_LABELS},
 {TEXT("Bob"),TEXT("步行镜头起伏"),0,1,1,1,SWITCH_LABELS},
 {TEXT("ClipFree"),TEXT("飞行穿墙"),0,1,1,1,SWITCH_LABELS},
 {TEXT("Detail"),TEXT("画面质量"),0,2,1,1,{TEXT("流畅"),TEXT("精细"),TEXT("超清")}},
 {TEXT("Fov"),TEXT("水平视野"),54,110,54,1},
 {TEXT("Limit"),TEXT("帧率上限"),0,4,0,1,{TEXT("不限"),TEXT("30"),TEXT("60"),TEXT("90"),TEXT("120")}},
 {TEXT("VSync"),TEXT("垂直同步"),0,1,0,1,SWITCH_LABELS},
 {TEXT("Hud"),TEXT("漫游提示"),0,1,1,1,SWITCH_LABELS},
 {TEXT("Counter"),TEXT("显示帧率"),0,1,0,1,SWITCH_LABELS},
 {TEXT("Volume"),TEXT("主音量"),0,100,100,1},
 {TEXT("Ambient"),TEXT("环境与交通"),0,100,100,1},
 {TEXT("Steps"),TEXT("脚步与落地"),0,100,100,1},
 {TEXT("Voice"),TEXT("广播音量"),0,100,100,1},
 {TEXT("Mute"),TEXT("全部静音"),0,1,0,1,SWITCH_LABELS},
 {TEXT("Announcement"),TEXT("机场广播"),0,1,1,1,SWITCH_LABELS}
};
#undef SWITCH_LABELS
float Scale(int32 W,int32 H){return FMath::Min(H/928.f,W/850.f);}
FVector2D Origin(int32 W,int32 H){
 const float Z=Scale(W,H);
 return FVector2D(W-(Width+36)*Z,.5*(H-Height*Z));
}
FString ClockLabel(int32 T){return FString::Printf(TEXT("%02d:%02d"),T/60,T%60);}
FString Phase(int32 T){
 return T<300||T>=1150?TEXT("夜间"):T<433?TEXT("清晨"):T<660?TEXT("上午"):T<840?TEXT("正午"):T<1000?TEXT("午后"):TEXT("黄昏");
}
FString Format(int32 K,int32 N){
 if(Choices[K].Segmented())return Choices[K].Values[N];
 switch(K){
  case Minute:return ClockLabel(N);
  case Exposure:return FString::Printf(TEXT("%+.1f EV"),N*.1);
  case Walking:return FString::Printf(TEXT("%.1f m/s"),N*.1);
  case Flight:case Sensitivity:return FString::Printf(TEXT("%.2f×"),N*.01);
  case Fov:return N==54?TEXT("自动"):FString::Printf(TEXT("%d°"),N);
  default:return FString::Printf(TEXT("%d%%"),N);
 }
}
int32 RowY(int32 K){
 if(K==Minute)return TimeY;
 if(K==ClockRate)return 497;
 if(K==Exposure)return 580;
 return RowStart+RowStride*(K-(K>=Volume?Volume:K>=Detail?Detail:Walking))+32;
}
int32 RowCount(int32 P){return First[P+1]-First[P];}
void FSettings::Defaults(){
 for(int32 I=0;I<Count;++I)V[I]=Choices[I].Default;
 ClockSeconds=0.;
}
static FString Profile(){return FPaths::ProjectSavedDir()/TEXT("Config/AtlasPreferences.ini");}
void FSettings::Read(const FString& Path){
 TArray<FString> Lines;
 if(!FFileHelper::LoadFileToStringArray(Lines,*Path))return;
 for(const FString& L:Lines){
   FString K,S;
   if(!L.Split(TEXT("="),&K,&S)||S.Len()>7||!S.IsNumeric())continue;
   for(int32 I=0;I<Count;++I){
     const auto& C=Choices[I];
     if(K==C.Key){
       int32 N;
       if(LexTryParseString(N,*S)&&N>=C.Min&&N<=C.Max)V[I]=N;
       break;
     }
   }
 }
}
bool FSettings::Write(const FString& Path) const {
 auto& FM=IFileManager::Get();
 if(!FM.MakeDirectory(*FPaths::GetPath(Path),true))return false;
 FString Text=TEXT("[PVG.Atlas]\r\n");
 for(int32 I=0;I<Count;++I)Text+=FString::Printf(TEXT("%s=%d\r\n"),Choices[I].Key,V[I]);
 const FString Temp=Path+TEXT(".tmp");
 return FFileHelper::SaveStringToFile(Text,*Temp,FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM)
     &&FM.Move(*Path,*Temp,true,false,false,true);
}
static void ConsoleValue(const TCHAR* Name,float Value){
 if(auto* V=IConsoleManager::Get().FindConsoleVariable(Name))V->Set(Value,ECVF_SetByConsole);
}
}

void AAtlasFly::SaveOptions(){
 if((Prefs.Isolated&&OptionsOut.IsEmpty())||!Prefs.Dirty)return;
 const FString Path=OptionsOut.IsEmpty()?AtlasPrefs::Profile():OptionsOut/TEXT("TestPreferences.ini");
 Prefs.WriteFailed=!Prefs.Write(Path);
 Prefs.Dirty=Prefs.WriteFailed;
 if(Prefs.WriteFailed)UE_LOG(LogTemp,Warning,TEXT("PVG_SETTINGS could not write %s"),*AtlasPrefs::Profile());
}
void AAtlasFly::EndPlay(const EEndPlayReason::Type Reason){
 SaveOptions();
 Super::EndPlay(Reason);
}
void AAtlasFly::ApplyOptions(){
 using namespace AtlasPrefs;
 Quality(Prefs.V[Detail]==0);
 SetClock(Prefs.V[Minute]);
 Info=Prefs.V[Hud]!=0;
 if(Walk){Walk->Muted=Prefs.V[Mute]!=0;Walk->QuietPA=Prefs.V[Announcement]==0;}
 Optics->SetFieldOfView(Prefs.BaseFov(Lens));
 ConsoleValue(TEXT("t.MaxFPS"),float(Caps[Prefs.V[Limit]]));
 ConsoleValue(TEXT("r.VSync"),float(Prefs.V[Sync]));
}
void AAtlasFly::LoadOptions(){
 using namespace AtlasPrefs;
 const TCHAR* Command=FCommandLine::Get();
 OptionsTest=FParse::Param(Command,TEXT("AtlasOptionsTest"));
 Prefs.Isolated=SelfTest||WalkTest||OptionsTest||GroundTest||FParse::Param(Command,TEXT("AtlasIgnoreSettings"))||
                FParse::Param(Command,TEXT("RenderOffscreen"))||FParse::Param(Command,TEXT("AtlasTour"))||
                FParse::Param(Command,TEXT("AtlasAudit"))||FParse::Param(Command,TEXT("AtlasRouteTest"))||
                FParse::Value(Command,TEXT("AtlasOut="),Dir);
 if(OptionsTest&&FParse::Value(Command,TEXT("AtlasOptionsOut="),OptionsOut)&&!OptionsOut.IsEmpty()){
    IFileManager::Get().MakeDirectory(*OptionsOut,true);
    ReloadTest=FParse::Param(Command,TEXT("AtlasReloadTest"));
    if(ReloadTest)Prefs.Read(OptionsOut/TEXT("TestPreferences.ini"));
 }
 if(!Prefs.Isolated)Prefs.Read(Profile());
 int32 Preset;
 if(FParse::Value(Command,TEXT("AtlasTime="),Preset))Prefs.V[Minute]=Presets[FMath::Clamp(Preset,0,2)+2];
 int32 StartMinute;
 if(FParse::Value(Command,TEXT("AtlasMinute="),StartMinute))Prefs.V[Minute]=FMath::Clamp(StartMinute,0,1439);
 if(FParse::Param(Command,TEXT("AtlasFast")))Prefs.V[Detail]=0;
 if(FParse::Param(Command,TEXT("AtlasClean")))Prefs.V[Hud]=0;
 ApplyOptions();
}
void AAtlasFly::SetOption(int32 Key,int32 Value){
 using namespace AtlasPrefs;
 if(Key<0||Key>=Count)return;
 const auto& C=Choices[Key];
 const int32 NewValue=FMath::Clamp(Value,C.Min,C.Max);
 if(Prefs.V[Key]==NewValue){
    if(Key==Hud)Info=NewValue!=0;
    return;
 }
 Prefs.V[Key]=NewValue;
 Prefs.Dirty=true;
 switch(Key){
  case Minute:Prefs.ClockSeconds=0.;SetClock(NewValue);break;
  case Exposure:SetClock(Prefs.V[Minute]);break;
  case Fov:Optics->SetFieldOfView(Prefs.BaseFov(Lens));break;
  case Detail:Quality(NewValue==0);break;
  case Limit:ConsoleValue(TEXT("t.MaxFPS"),float(Caps[NewValue]));break;
  case Sync:ConsoleValue(TEXT("r.VSync"),float(NewValue));break;
  case Hud:Info=NewValue!=0;if(Walk)Walk->Help=false;break;
  case Mute:if(Walk)Walk->Muted=NewValue!=0;break;
  case Announcement:if(Walk){Walk->QuietPA=NewValue==0;Walk->UntilPA=NewValue?5.9:24.;}break;
  default:break;
 }
}
void AAtlasFly::AdvanceClock(float Dt){
 using namespace AtlasPrefs;
 if(Prefs.Open||!Prefs.V[ClockRate])return;
 Prefs.ClockSeconds+=Dt*Rates[Prefs.V[ClockRate]];
 if(Prefs.ClockSeconds<60.)return;
 int32 Delta=FMath::FloorToInt(Prefs.ClockSeconds/60.);
 Prefs.ClockSeconds-=Delta*60.;
 SetClock((Prefs.V[Minute]+Delta)%1440);
 Prefs.Dirty=true;
}
void AAtlasFly::Grade(int32 Mode){
 Prefs.ClockSeconds=0.;
 SetClock(AtlasPrefs::Presets[FMath::Clamp(Mode,0,2)+2]);
 Prefs.Dirty=true;
}
void AAtlasFly::SetClock(int32 Minutes){
 // Art-directed local time. Interpolate the original noon, dusk and night grades,
 // including interior fittings and runway lighting. The two midnights match.
 struct FKeyframe { int32 T; float Pitch,Yaw,Power,Warm,Night; };
 static constexpr FKeyframe Keys[]={
    {0,   -29, 130,.145f,0,1}, {290,-15,216,.115f,0,1},
    {322, -1,  244,.008f,.67f,.985f},{360,-5.4f,241,4.2f,1,.48f},
    {420, -16, 228,8.1f,.67f,.1f},{540,-32,196,9.1f,.20f,0},
    {720, -40, 124,9.45f,0,0},{915,-30,106,9.18f,.18f,0},
    {1050,-11.2f,89,7.82f,1,.18f},{1090,-4,84,3.2f,1,.56f},
    {1125,-1,  81,.008f,.57f,.985f},{1170,-11,96,.082f,0,1},
    {1320,-21,124,.145f,0,1},{1440,-29,130,.145f,0,1}
 };
 Minutes=FMath::Clamp(Minutes,0,1439);
 Prefs.V[AtlasPrefs::Minute]=Minutes;
 int32 I=1;while(Minutes>Keys[I].T)++I;
 const auto& A=Keys[I-1];const auto& B=Keys[I];
 const float T=float(Minutes-A.T)/(B.T-A.T);
 const float S=T*T*(3.f-2.f*T);
 const float Warm=FMath::Lerp(A.Warm,B.Warm,S);
 const float Night=FMath::Lerp(A.Night,B.Night,S);
 Darkness=Night;
 const float Moon=FMath::Clamp((Night-.18f)/.82f,0.f,1.f);
 auto Mix=[&](float Day,float Evening,float Late){return FMath::Lerp(FMath::Lerp(Day,Evening,Warm),Late,Moon);};
 auto Color=[&](FLinearColor Day,FLinearColor Evening,FLinearColor Late){return FMath::Lerp(FMath::Lerp(Day,Evening,Warm),Late,Moon);};
 LightMode=Night>.66f?2:Warm>.46f?1:0;
 LampFactor=Mix(1.f,.791f,.474f);
 if(Sun){
   Sun->SetWorldRotation(FRotator(FMath::Lerp(A.Pitch,B.Pitch,T),FMath::Lerp(A.Yaw,B.Yaw,T),0.));
   Sun->SetIntensity(FMath::Lerp(A.Power,B.Power,S));
   Sun->SetLightColor(Color(FLinearColor::White,FLinearColor::White,FLinearColor(.34f,.50f,1.f)));
   Sun->SetTemperature(Mix(6350.f,5230.f,8600.f));
   Sun->SetAtmosphereSunLight(Minutes>=322&&Minutes<1125);
   Sun->SetLightSourceAngle(Mix(1.25f,2.2f,1.25f));
 }
 if(Air){
    Air->SetFogDensity(Mix(.00255f,.0041f,.006f));
    Air->SetFogInscatteringColor(Color({.59f,.735f,.87f},{.56f,.423f,.328f},{.011f,.025f,.059f}));
 }
 if(Sky)Sky->SetIntensity(Mix(1.29f,1.56f,.32f));
 for(UMaterialInstanceDynamic* D:Dynamics)if(D)D->SetScalarParameterValue(TEXT("Night"),Night);
 auto& Post=Optics->PostProcessSettings;
 Post.bOverride_AutoExposureBias=true;
 Post.AutoExposureBias=Mix(.32f,1.12f,2.3f)+.1f*Prefs.V[AtlasPrefs::Exposure];
 Optics->PostProcessBlendWeight=1.f;
}
