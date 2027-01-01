#include "AtlasFly.h"
#include "Passenger.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/Font.h"
#include "CanvasItem.h"
#include "Styling/CoreStyle.h"

namespace
{
using V=FVector2D;
using C=FLinearColor;
const C Panel(.003f,.011f,.022f,.977f),Tint(.011f,.031f,.053f),Stroke(.053f,.117f,.158f);
const C Neutral(.016f,.046f,.070f),Selected(.015f,.096f,.118f),Highlight(.016f,.193f,.192f);
const C Ice(.933f,.973f,1.f),Soft(.52f,.69f,.76f),Muted(.335f,.507f,.599f);
const C Accent(.106f,.874f,.721f),DarkText(.002f,.018f,.025f),Amber(1.f,.622f,.17f),Warn(1.f,.405f,.309f);

struct FAtlasCanvas
{
 AHUD& Hud;
 UCanvas* Surface;
 V Zero;
 float Z;
 void Box(double X,double Y,double W,double H,C Color)const{
    Hud.DrawRect(Color,Zero.X+X*Z,Zero.Y+Y*Z,W*Z,H*Z);
 }
 void Line(double X,double Y,double X1,double Y1,C Color,float Thickness=2.f)const{
    Hud.DrawLine(Zero.X+X*Z,Zero.Y+Y*Z,Zero.X+X1*Z,Zero.Y+Y1*Z,Color,Thickness*Z);
 }
 void Label(const FString& T,double X,double Y,float H,C Color,bool Center=false,bool Bold=false)const{
    const float Size=FMath::Max(8.f,FMath::RoundToFloat(H*Z*.68f));
    auto Font=FCoreStyle::GetDefaultFontStyle(Bold?TEXT("Bold"):TEXT("Regular"),Size);
    FCanvasTextItem Item(V(FMath::RoundToDouble(Zero.X+X*Z),FMath::RoundToDouble(Zero.Y+Y*Z)),FText::FromString(T),Font,Color);
    Item.Font=GEngine->GetMediumFont();Item.bCentreY=true;Item.bCentreX=Center;
    Surface->DrawItem(Item);
 }
 void Ring(double X,double Y,double R,C Color,float Weight=2.f)const{
    V Prev(X+R,Y);
    for(int I=1;I<=32;++I){
       const double A=2.*UE_DOUBLE_PI*I/32.;
       const V Next(X+R*FMath::Cos(A),Y+R*FMath::Sin(A));
       Line(Prev.X,Prev.Y,Next.X,Next.Y,Color,Weight);Prev=Next;
    }
 }
 void Chip(const FString& T,double X,double Y,double W,double H,bool On,bool Hot)const{
    Box(X,Y,W,H,On?Highlight:Hot?Selected:Neutral);
    if(On)Box(X,Y+H-3,W,3,Accent);
    Label(T,X+W*.5,Y+H*.5,22,On?Ice:Hot?Accent:Soft,true,On);
 }
};
}

void AAtlasHud::NavigationOverlay(AAtlasFly* Cam){
 const float Z=AAtlasFly::UiScale(Canvas->SizeX,Canvas->SizeY);
 if(Z<=0)return;
 const FAtlasCanvas U{*this,Canvas,AAtlasFly::DirectoryOrigin(Canvas->SizeX,Canvas->SizeY),Z};
 const bool Inside=Cam->Walk&&Cam->Walk->Indoors();
 const bool Places=Cam->bDirectory||(Cam->Walk&&Cam->Walk->Menu);
 const int32 Hover=Cam->HoverNav;
 U.Box(0,-67,1280,58,Panel);
 for(int32 I=0;I<2;++I){
    const int X=I*199;
    const bool On=I==int(Places);const C Ink=On?DarkText:Hover==I?Accent:Soft;
    U.Box(X,-67,195,58,On?Accent:Hover==I?Selected:Tint);
    U.Label(I?TEXT("观景点"):TEXT("地图"),X+112,-38,25,Ink,true,true);
    if(I==0){
       for(int J=0;J<4;++J)U.Line(X+43+J*8,-47-(J%2)*4,X+43+J*8,-26-(J%2)*4,Ink,1.7f);
       for(int K:{-47,-26})for(int J=0;J<3;++J)U.Line(X+43+J*8,K-(J%2)*4,X+51+J*8,K-((J+1)%2)*4,Ink,1.7f);
    }else{
       U.Line(X+34,-41,X+34,-27,Ink);U.Line(X+34,-27,X+60,-27,Ink);
       U.Line(X+60,-27,X+60,-45,Ink);U.Line(X+60,-45,X+34,-45,Ink);U.Line(X+34,-45,X+34,-41,Ink);
       U.Line(X+41,-47,X+53,-47,Ink,4);U.Ring(X+47,-36,5.5,Ink,1.7f);
    }
 }
 U.Box(430,-55,1.5,34,Stroke);
 if(Places){
    U.Chip(TEXT("室内观景"),465,-62,175,48,Cam->bDirectory&&Cam->bIndoorGallery,Hover==2);
    U.Chip(TEXT("机场外景"),644,-62,175,48,Cam->bDirectory&&!Cam->bIndoorGallery,Hover==3);
    U.Chip(TEXT("旅客地点"),823,-62,156,48,!Cam->bDirectory,Hover==5);
    U.Label(TEXT("Tab  模块"),1059,-49,16,Soft,true,true);
    U.Label(TEXT("Z  范围"),1059,-27,16,Soft,true,true);
 }else{
    U.Chip(Inside?TEXT("本层地图"):TEXT("复位地图"),465,-62,175,48,!Cam->bMap,Hover==2);
    U.Chip(TEXT("全场地图"),644,-62,175,48,Cam->bMap,Hover==3);
    U.Label(Inside?TEXT("Tab  切换模块     Z  切换范围"):TEXT("Tab  观景点     Z  复位地图"),852,-38,18,Soft);
 }
 U.Chip(TEXT("M   关闭"),1140,-62,140,48,false,Hover==4);
}

void AAtlasHud::OptionsOverlay(AAtlasFly* Cam)
{
 using namespace AtlasPrefs;
 const int32 W=Canvas->SizeX,H=Canvas->SizeY;
 const float Z=Scale(W,H);
 if(Z<=0.f)return;
 const V O=Origin(W,H);
 const FAtlasCanvas U{*this,Canvas,O,Z};
 const auto& S=Cam->Prefs;
 const int32 T=S.V[Minute],Rows=RowCount(S.Page);
 auto Over=[&](double X,double Y,double DX,double DY){
    return S.Confirm<0&&S.Pointer.X>=X&&S.Pointer.X<X+DX&&S.Pointer.Y>=Y&&S.Pointer.Y<Y+DY;
 };
 // Keep the airport visible on the left so changes can be judged in the scene.
 if(O.X>411.*Z){
    const FAtlasCanvas L{*this,Canvas,V(36*Z,H-(126*Z)),Z};
    const bool Walk=Cam->Walk&&Cam->Walk->Active;
    const FString Place=Walk?Cam->Walk->Header:Cam->Place;
    const double Span=FMath::Min((O.X/Z)-65.,FMath::Max(360.,Place.Len()*21.+64.));
    L.Box(0,0,Span,93,Panel);L.Box(0,0,4,93,Accent);
    L.Label(FString::Printf(TEXT("PVG     /     %s     ·     %s"),*ClockLabel(T),*Phase(T)),23,26,20,Accent,false,true);
    const int32 Letters=FMath::Max(6,FMath::FloorToInt((Span-47.)/21.));
    L.Label(Place.Len()>Letters?Place.Left(Letters-1)+TEXT("…"):Place,23,61,23,Ice);
 }
 U.Box(-6,6,Width+6,Height,C(0,0,0,.21f));
 U.Box(0,0,Width,Height,Panel);
 U.Box(0,0,Width,4,Accent);
 U.Label(TEXT("漫游设置"),36,53,37,Ice,false,true);
 U.Label(TEXT("PVG    /    SETTINGS"),224,56,18,Accent,false,true);
 U.Box(668,26,68,56,Over(668,26,68,56)?Selected:Neutral);
 U.Label(TEXT("Esc"),702,54,21,Ice,true,true);
 const TCHAR* Tabs[]={TEXT("时间"),TEXT("操作"),TEXT("画面"),TEXT("声音"),TEXT("按键")};
 for(int32 I=0;I<Pages;++I){
    const int X=TabStart+I*TabWidth;
    U.Chip(Tabs[I],X,103,TabWidth-3,62,S.Page==I,Over(X,103,TabWidth,62));
 }
 if(S.Page==0){
    U.Box(36,188,700,178,S.Row==0?Selected:Tint);
    if(!S.Row)U.Box(36,188,3,178,Accent);
    U.Label(ClockLabel(T),58,235,58,Ice,false,true);
    U.Label(Phase(T),273,239,25,Amber,false,true);
    U.Label(TEXT("场景时间"),372,239,20,Soft);
    for(int32 J=0;J<2;++J){
       const int X=540+J*90;
       U.Box(X,211,84,54,Over(X,211,84,54)?Highlight:Neutral);
       U.Label(J?TEXT("+1 分"):TEXT("−1 分"),X+42,238,19,Ice,true);
    }
    static const C Band[]={C(.019f,.057f,.15f),C(.073f,.097f,.24f),C(.876f,.35f,.155f),C(.285f,.626f,.92f),C(.378f,.852f,1.f),C(.20f,.57f,.93f),C(.99f,.406f,.12f),C(.086f,.11f,.23f),C(.019f,.057f,.15f)};
    for(int32 I=0;I<128;++I){
       const float D=I/16.f;int32 K=I/16;
       const float Step=(TimeRight-TimeLeft)/128.f;
       U.Box(TimeLeft+I*Step,TimeY-8,Step+.65,16,FMath::Lerp(Band[K],Band[K+1],D-K));
    }
    for(int32 I=0;I<=24;++I){
       const float X=TimeLeft+(TimeRight-TimeLeft)*I/24.f;
       U.Box(X,TimeY-13-(I%6==0?6:0),1.5,I%6==0?9:4,I%6==0?Ice:Muted);
       if(I%6==0)U.Label(FString::Printf(TEXT("%02d"),I),X+(I==0?7:I==24?-7:0),343,17,Soft,true);
    }
    const float Pin=TimeLeft+(TimeRight-TimeLeft)*T/1440.f;
    U.Box(Pin-5,TimeY-19,10,38,DarkText);U.Box(Pin-3,TimeY-17,6,34,Ice);
    const TCHAR* Names[]={TEXT("清晨"),TEXT("上午"),TEXT("正午"),TEXT("黄昏"),TEXT("夜间")};
    for(int32 I=0;I<5;++I){
       const int X=36+I*140;
       const bool On=T==Presets[I];
       U.Box(X,382,136,62,On?Highlight:Over(X,382,136,62)?Selected:Neutral);
       U.Label(Names[I],X+68,401,20,On?Ice:Soft,true,true);
       U.Label(ClockLabel(Presets[I]),X+68,427,16,On?Ice:Accent,true);
    }
 }
 for(int32 Row=0;Row<Rows;++Row){
    const int32 Key=First[S.Page]+Row;
    if(Key==Minute)continue;
    const auto& Def=Choices[Key];const int32 N=S.V[Key],Y=RowY(Key);
    const bool Focus=Row==S.Row;
    U.Box(36,Y-35,700,70,Focus?Selected:Tint);
    if(Focus)U.Box(36,Y-35,3,70,Accent);
    U.Label(Def.Title,57,Y,23,Focus?Ice:Soft,false,Focus);
    if(Def.Segmented()){
       const double Span=Def.Max==1?218.:468.;
       const double Length=Span/(Def.Max+1);
       for(int32 J=0;J<=Def.Max;++J){
          const double X=718.-Span+J*Length;
          const bool On=J==N;
          const bool Hover=Over(X,Y-23,Length,46);
          U.Box(X,Y-23,Length-4,46,On?(Def.Max==1&&J==0?Stroke:Highlight):Hover?Stroke:Neutral);
          U.Label(Def.Values[J],X+Length*.5-2,Y,20,On?Ice:Hover?Accent:Soft,true,On);
       }
    }else{
       const double Pin=TrackLeft+(TrackRight-TrackLeft)*double(N-Def.Min)/(Def.Max-Def.Min);
       U.Box(TrackLeft,Y-2.5,TrackRight-TrackLeft,5,Stroke);
       U.Box(TrackLeft,Y-2.5,Pin-TrackLeft,5,Accent);
       U.Box(Pin-4,Y-11,8,22,Focus?Ice:Accent);
       for(int J=0;J<2;++J){
          const int X=J==0?214:595;
          U.Box(X,Y-21,41,42,Over(X,Y-21,41,42)?Highlight:Neutral);
          U.Label(J?TEXT("+"):TEXT("−"),X+20,Y-1,23,Ice,true,true);
       }
       U.Label(Format(Key,N),684,Y,19.5f,Focus?Ice:Accent,true,true);
    }
 }
 if(S.Page==4){
    const TCHAR* Col1[][2]={
      {TEXT("WASD"),TEXT("移动")},{TEXT("Shift / Ctrl"),TEXT("加速 / 慢行")},{TEXT("空格"),TEXT("步行跳跃")},{TEXT("V"),TEXT("原地起飞 / 降落")},
      {TEXT("Q / E"),TEXT("飞行下降 / 上升")},{TEXT("滚轮"),TEXT("调节飞行速度")},{TEXT("Z / X"),TEXT("飞行变焦")},{TEXT("Home"),TEXT("全场鸟瞰")}
    };
    const TCHAR* Col2[][2]={
      {TEXT("M"),TEXT("地图 / 观景点")},{TEXT("G / F3"),TEXT("地点 / 搜索")},{TEXT("E"),TEXT("乘梯、乘车、坐下")},{TEXT("T / N"),TEXT("自动步行 / 取消引导")},
      {TEXT("L / F"),TEXT("时段 / 画质")},{TEXT("J / P"),TEXT("静音 / 广播")},{TEXT("F8 / F9"),TEXT("隐藏提示 / 截图")},{TEXT("F11"),TEXT("全屏 / 窗口")}
    };
    for(int32 I=0;I<8;++I)for(int32 J=0;J<2;++J){
       const int X=36+J*353,Y=195+I*57;
       const auto& Pair=J?Col2[I]:Col1[I];
       U.Box(X,Y,347,52,I%2?Neutral:Tint);
       U.Label(Pair[0],X+15,Y+26,19,Accent,false,true);
       U.Label(Pair[1],X+137,Y+26,19,Ice);
    }
 }
 const FString Notes[]={
   TEXT("拖动时间轴实时预览。返回后按所选流速推进，Shift + 方向键按小时调节。"),
   FString::Printf(TEXT("Shift 冲刺 %.1f m/s    ·    V 原地起降    ·    空格跳跃    ·    滚轮调飞行速度"),S.GroundSpeed(true,false)),
   TEXT("自动视野沿用各观景点的镜头。F11 切换全屏，流畅模式可降低显卡负载。"),
   TEXT("室内漫游可听到旅客、广播和捷运。J 切换静音，P 开关机场广播。"),
   TEXT("Shift+B 直达跑道。全场地图按 Shift 单击落地。下落时可按住 Q 加速。")
 };
 U.Label(Notes[S.Page],40,684,18,Soft);
 U.Box(36,710,700,1.4,Stroke);
 U.Label(TEXT("Tab  切页      ↑ ↓  选择      ← →  调整      Enter  确认"),40,741,18,Soft);
 U.Label(S.Dirty?TEXT("返回时自动保存"):TEXT("设置即时生效"),650,741,18,Accent,true);
 const TCHAR* ActionNames[]={TEXT("恢复默认"),TEXT("退出游戏"),TEXT("保存并返回")};
 for(int32 I=0;I<Actions;++I){
    const int X=ActionLeft[I],Span=ActionWidth[I];
    const bool Focus=S.Row==Rows&&S.Action==I;
    const bool Hot=Focus||Over(X,778,Span,60);
    U.Box(X,778,Span,60,I==Resume?(Hot?Ice:Accent):Hot?Selected:Neutral);
    if(Focus)U.Box(X,834,Span,4,I==Exit?Warn:Ice);
    U.Label(ActionNames[I],X+Span*.5,808,22,I==Resume?DarkText:I==Exit?Warn:Ice,true,true);
 }
 if(S.Confirm>=0){
    const bool Quit=S.Confirm==Exit;
    DrawRect(C(.001f,.003f,.009f,.63f),0,0,W,H);
    U.Box(94,308,584,250,Panel);U.Box(94,308,584,4,Quit?Warn:Accent);
    U.Label(Quit?TEXT("退出机场漫游？"):TEXT("恢复所有默认设置？"),386,365,30,Ice,true,true);
    U.Label(Quit?TEXT("将保存当前设置并关闭游戏。"):TEXT("将重置时间、操作、画面和声音设置。"),386,418,21,Soft,true);
    U.Chip(TEXT("取消    Esc"),133,464,232,58,!S.ConfirmYes,false);
    U.Chip(Quit?TEXT("保存并退出"):TEXT("恢复默认"),407,464,232,58,S.ConfirmYes,false);
 }
}
