#pragma once
#include "CoreMinimal.h"

// One source of truth for keyboard increments, mouse controls and disk validation.
namespace AtlasPrefs
{
enum EOption : int32 {
 Minute,ClockRate,Exposure,
 Walking,Flight,Sensitivity,Invert,Bob,ClipFree,
 Detail,Fov,Limit,Sync,Hud,Counter,
 Volume,Ambient,Steps,Voice,Mute,Announcement,
 Count
};
struct FChoice {
 const TCHAR* Key;
 const TCHAR* Title;
 int32 Min,Max,Default,Step;
 const TCHAR* Values[5]={};
 bool Segmented() const {return Values[0]!=nullptr;}
};
extern const FChoice Choices[Count];
inline constexpr int32 Rates[]={0,1,10,60,300};
inline constexpr int32 Caps[]={0,30,60,90,120};
inline constexpr int32 Presets[]={360,540,720,1050,1320};
inline constexpr int32 Pages=5;
inline constexpr int32 First[]={Minute,Walking,Detail,Volume,Count,Count};
inline constexpr int32 Width=772, Height=866;
inline constexpr int32 RowStart=197, RowStride=78, TrackLeft=276, TrackRight=577;
inline constexpr int32 TimeLeft=58,TimeRight=714,TimeY=312;
inline constexpr int32 TabStart=36,TabWidth=140;
inline constexpr int32 Actions=3;
inline constexpr int32 Reset=0,Exit=1,Resume=2;
inline constexpr int32 ActionLeft[]={36,235,464};
inline constexpr int32 ActionWidth[]={185,185,272};
float Scale(int32 W,int32 H);
FVector2D Origin(int32 W,int32 H);
FString ClockLabel(int32 Time);
FString Phase(int32 Time);
FString Format(int32 Key,int32 Value);
int32 RowY(int32 Key);
int32 RowCount(int32 Page);

struct FSettings {
 int32 V[Count]={};
 bool Open=false,Isolated=false;
 bool Dirty=false,WriteFailed=false;
 int32 Page=0,Row=0,Action=Resume,Hover=-1,Drag=-1,Confirm=-1;
 bool ConfirmYes=false;
 FVector2D Pointer=FVector2D(-1000.,-1000.);
 double ClockSeconds=0.;
 float Hold=0.f,Repeat=0.f;
 int32 RepeatDirection=0;
 FSettings(){Defaults();}
 void Defaults();
 void Read(const FString& Path);
 bool Write(const FString& Path) const;
 int32 Get(EOption K)const{return V[K];}
 float BaseFov(float Lens)const{return V[Fov]==54?Lens:float(V[Fov]);}
 float ScaleFlight()const{return V[Flight]*.01f;}
 double GroundSpeed(bool Fast,bool Slow)const{return V[Walking]*.1*(Slow?.25:Fast?2.5:1.);}
 void Mouse(float& X,float& Y)const {
    X*=V[Sensitivity]*.01f;
    Y*=V[Sensitivity]*(V[Invert]?-.01f:.01f);
 }
};
}
