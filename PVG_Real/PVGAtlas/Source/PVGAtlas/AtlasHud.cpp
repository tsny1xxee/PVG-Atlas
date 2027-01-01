#include "AtlasFly.h"
#include "Passenger.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/Font.h"
#include "CanvasItem.h"
#include "Styling/CoreStyle.h"
#include "Engine/Texture2D.h"

void AAtlasHud::DrawHUD(){
 Super::DrawHUD();
 AAtlasFly* Cam=Cast<AAtlasFly>(GetOwningPawn());
 if(!Canvas||!Cam||Cam->HideFrames>0)return;
 if(Cam->Prefs.Open){OptionsOverlay(Cam);return;}
 if(!Cam->bMap&&!Cam->bDirectory&&Cam->Walk&&(Cam->Walk->Active||Cam->Walk->Menu))PassengerOverlay(Cam);
 else AtlasOverlay(Cam);
 if(Cam->IsNavigating()){NavigationOverlay(Cam);return;}
 if(Cam->Prefs.V[AtlasPrefs::Counter]){
    const float S=AAtlasFly::UiScale(Canvas->SizeX,Canvas->SizeY);
    DrawRect(FLinearColor(.003f,.011f,.021f,.9f),Canvas->SizeX-147*S,Canvas->SizeY-67*S,124*S,44*S);
    FCanvasTextItem Fps(FVector2D(Canvas->SizeX-85*S,Canvas->SizeY-45*S),
       FText::FromString(FString::Printf(TEXT("%d  FPS"),FMath::RoundToInt(Cam->LiveFPS))),
       FCoreStyle::GetDefaultFontStyle(TEXT("Bold"),FMath::Max(8.f,FMath::RoundToFloat(14*S))),FLinearColor(.18f,.92f,.81f));
    Fps.Font=GEngine->GetMediumFont();Fps.bCentreX=Fps.bCentreY=true;Canvas->DrawItem(Fps);
 }
}
void AAtlasHud::AtlasOverlay(AAtlasFly* Cam){
 const float W=Canvas->SizeX,H=Canvas->SizeY;
 const float z=FMath::Max(.25f,AAtlasFly::UiScale(W,H));
 const FLinearColor white(.93f,.975f,1.f),pale(.59f,.744f,.82f),mint(.23f,.85f,.744f),gold(1.f,.664f,.245f);
 const FLinearColor ink(.004f,.014f,.027f,.87f),deep(.007f,.019f,.032f,.975f);
 auto txt=[&](const FString& T,double X,double Y,float height,FLinearColor col,bool center=false){
    const float size=FMath::Max(8.f,FMath::RoundToFloat(height*z*.65f));
    auto Font=FCoreStyle::GetDefaultFontStyle(height>=25.f?TEXT("Bold"):TEXT("Regular"),size);
    FCanvasTextItem TextItem(FVector2D(FMath::RoundToDouble(X),FMath::RoundToDouble(Y)),FText::FromString(T),Font,col);
    // The runtime canvas also checks the UFont pointer when a SlateFontInfo is supplied.
    TextItem.Font=GEngine->GetMediumFont();
    TextItem.bCentreX=center;TextItem.bCentreY=true;
    Canvas->DrawItem(TextItem);
 };
 auto vline=[&](FVector2D P,FVector2D Q,FLinearColor c,float t){
    DrawLine((float)P.X,(float)P.Y,(float)Q.X,(float)Q.Y,c,t*z);
 };
 auto mark=[&](double cx,double cy,double size,FLinearColor c){
    const float S=static_cast<float>(size*z);
    DrawRect(c,static_cast<float>(cx)-S*.5f,static_cast<float>(cy)-S*.5f,S,S);
 };
 const auto Where=Cam->GetActorLocation()*.01;
 const FString Mood=AtlasPrefs::ClockLabel(Cam->Prefs.V[AtlasPrefs::Minute]);
 if(Cam->bDirectory){
    const auto O=AAtlasFly::DirectoryOrigin(W,H);
    const float left=static_cast<float>(O.X),top=static_cast<float>(O.Y);
    const FString Head[]={TEXT("全场与跑道"),TEXT("T1  与  T2"),TEXT("卫星厅与远机坪"),TEXT("交通、货运与周边")};
    const FString Hall[]={TEXT("航站楼出发与到达"),TEXT("五洲步道、展陈与中庭"),TEXT("卫星厅、捷运与远机位")};
    const bool Indoors=Cam->bIndoorGallery;
    const float DX=Cam->ViewWidth(),DY=Cam->ViewHeight();
    DrawRect(FLinearColor(.002f,.006f,.012f,.64f),0,0,W,H);
    DrawRect(FLinearColor(.003f,.013f,.025f,.958f),left,top,1280*z,802*z);
    DrawRect(mint,left,top,1280*z,3*z);
    txt(Indoors?TEXT("浦东国际机场     /     室内观景"):TEXT("浦东国际机场     /     机场外景"),left+30*z,top+46*z,31.f,white);
    txt(FString::Printf(TEXT("PVG      ·      %s      /      %d  个视角"),*Mood,Cam->ViewCount()),left+974*z,top+47*z,21.f,mint);
    DrawRect(FLinearColor(.036f,.088f,.117f,.91f),left+28*z,top+85*z,1224*z,2*z);
    for(int col=0;col<Cam->ViewCols();++col){
        const float x=left+(25+DX*col)*z;
        txt(Indoors?Hall[col]:Head[col],x+9*z,top+114*z,23.f,mint);
        for(int row=0;row<Cam->ViewRows();++row){
            int i=row+col*Cam->ViewRows();
            if(i>=Cam->ViewCount())break;
            int id=Cam->DirectoryId(i);
            const float y=top+(143.f+DY*row)*z;
            const bool Sel=Cam->Selection==i;
            const bool Current=id==Cam->Shot;
            if(Sel)DrawRect(FLinearColor(.023f,.216f,.203f,.828f),x,y,(DX-11)*z,(DY-1)*z);
            else if(row%2==0)DrawRect(FLinearColor(.027f,.056f,.079f,.39f),x,y,(DX-11)*z,(DY-1)*z);
            if(Current)DrawRect(gold,x,y+7*z,3*z,22*z);
            txt(FString::Printf(TEXT("%02d"),id),x+12*z,y+18*z,17.f,Current?gold:Sel?mint:pale);
            txt(Cam->DirectoryTitle(i),x+(Indoors?62:52)*z,y+18*z,20.f,Sel?white:Current?gold:pale);
        }
    }
    txt(TEXT("单击前往      ·      方向键选择      Enter   前往      L   切换光照      Tab   地图与测距"),left+34*z,top+768*z,20.f,white);
    txt(TEXT("G  /  Esc     返回"),left+1094*z,top+768*z,20.f,mint);
    return;
 }
 if(!Cam->bMap){
    const bool intro=Cam->Info&&Cam->Welcome>0.f;
    if(intro || (Cam->Info&&Cam->LabelTime>0.f)){
       DrawRect(ink,24*z,24*z,414*z,93*z);
       DrawRect(mint,24*z,24*z,4*z,93*z);
       txt(TEXT("PVG   /   上海浦东国际机场"),46*z,49*z,21.f,mint);
       txt(Cam->Place,46*z,85*z,26.f,white);
    }
    if(intro){
       const float y=H-121*z;
       DrawRect(ink,24*z,y,1077*z,97*z);
       txt(TEXT("WASD  移动      Q / E  下降与上升      滚轮  调速      Shift  加速      Ctrl  慢行      Z / X  变焦      M  地图与观景点      V  原地降落"),45*z,y+27*z,21.f,white);
       txt(TEXT("G  观景点     1–0  直达     Tab  下一个     B  跑道     空格  巡游     L  光照     H  帮助     Home  全景     F9  截图     Esc  设置"),45*z,y+67*z,20.f,pale);
       DrawRect(ink,W-269*z,24*z,245*z,93*z);
       txt(FString::Printf(TEXT("%s     ·     %s     ·     %s"),*Mood,Cam->bAutoTour?TEXT("巡游"):Cam->Prefs.V[AtlasPrefs::ClipFree]?TEXT("穿墙"):TEXT("飞行"),AtlasPrefs::Choices[AtlasPrefs::Detail].Values[Cam->Prefs.V[AtlasPrefs::Detail]]),W-245*z,49*z,19.f,mint);
       txt(FString::Printf(TEXT("%.0f m    /    %.0f m/s"),Where.Z,Cam->Speed*Cam->Prefs.ScaleFlight()),W-245*z,84*z,23.f,white);
    }
    return;
 }
 const auto& Plan=Cam->Plan;
 const auto B=FAtlasPlan::Bounds(W,H);
 const float x0=(float)(W*.5-B.X*.5),y0=(float)(H*.486-B.Y*.5);
 const float x1=(float)(x0+B.X),y1=(float)(y0+B.Y);
 DrawRect(FLinearColor(.002f,.006f,.012f,.69f),0,0,W,H);
 DrawRect(deep,x0-2*z,y0-3*z,(float)B.X+4*z,(float)B.Y+106*z);
 const auto P=[&](double x,double y){return Plan.Project({x,y},W,H);};
 const auto In=[&](FVector2D a,double radius=0.){return a.X>x0+radius&&a.X<x1-radius&&a.Y>y0+radius&&a.Y<y1-radius;};
 if(Cam->PlanTexture){
    auto Q0=Plan.Inverse({x0,y0},W,H), Q1=Plan.Inverse({x1,y1},W,H);
    Q0.X=FMath::Max(-7000.,Q0.X);Q0.Y=FMath::Min(6600.,Q0.Y);
    Q1.X=FMath::Min(7000.,Q1.X);Q1.Y=FMath::Max(-7400.,Q1.Y);
    const auto Top=P(Q0.X,Q0.Y),Bottom=P(Q1.X,Q1.Y);
    DrawTexture(Cam->PlanTexture,(float)Top.X,(float)Top.Y,(float)(Bottom.X-Top.X),(float)(Bottom.Y-Top.Y),
        (float)((Q0.X+7000.)/14000.),(float)((6600.-Q0.Y)/14000.),(float)((Q1.X-Q0.X)/14000.),(float)((Q0.Y-Q1.Y)/14000.),
        FLinearColor::White,EBlendMode::BLEND_Opaque);
 }
 txt(TEXT("左键前往   ·   Shift + 左键落地   ·   滚轮缩放   ·   WASD 平移   ·   右键测距   ·   C 清除"),x0+359*z,y1+25*z,19.f,mint);
 auto tag=[&](const FString& t,double x,double y,float width,FLinearColor col){
    auto q=P(x,y);
    if(!In(q,(width*.5+3)*z))return;
    DrawRect(ink,(float)q.X-width*.5f*z,(float)q.Y-14*z,width*z,28*z);
    txt(t,q.X,q.Y,18.5f,col,true);
 };
 if(Plan.Span<11400.){
   tag(TEXT("T1"),-211,1430,42,mint);tag(TEXT("T2"),453,1430,42,mint);
   tag(TEXT("S1"),-275,-464,42,mint);tag(TEXT("S2"),555,-464,42,mint);
   tag(TEXT("T3   在建"),138,-2300,88,gold);
 }
 if(Plan.Span<4200.){tag(TEXT("磁浮"),124,1890,58,pale);tag(TEXT("塔台"),-126,460,58,pale);}
 if(Plan.Span<9300.){
    tag(TEXT("17R"),-1461,2430,46,white);tag(TEXT("35L"),-1461,-1410,46,white);
    tag(TEXT("17L"),-1000,3040,46,white);tag(TEXT("35R"),-1000,-1640,46,white);
    tag(TEXT("16R"),1259,2015,46,white);tag(TEXT("34L"),1259,-2200,46,white);
    tag(TEXT("16L"),1700,2240,46,white);tag(TEXT("34R"),1700,-2430,46,white);
    tag(TEXT("15"),3449,397,42,white);tag(TEXT("33"),3450,-3430,42,white);
 }
 if(Plan.Hover&&Plan.Ruler<2){
    auto Target=P(Plan.Cursor.X,Plan.Cursor.Y);
    if(In(Target,8*z))mark(Target.X,Target.Y,5.5,mint);
 }
 const auto Q=P(Where.Y,Where.X);
 if(In(Q,25*z)){
    const FVector D=FRotator(0,Cam->GetActorRotation().Yaw,0).Vector();
    FVector2D T(D.Y,-D.X),N(D.X,D.Y);
    vline(Q-T*(10*z)+N*(9*z),Q+T*(15*z),gold,3.5f);
    vline(Q-T*(10*z)-N*(9*z),Q+T*(15*z),gold,3.5f);mark(Q.X,Q.Y,6,gold);
 }
 // Compass direction for true north after the rigid local-axis rotation.
 const FVector2D Compass(x1-47*z,y0+67*z),Arrow(0.30852,-.95122),Normal(.95122,.30852);
 vline(Compass,Compass+Arrow*(32*z),white,2.7f);
 for(int j:{-1,1})vline(Compass+Arrow*(18*z)+Normal*(6*z*j),Compass+Arrow*(32*z),white,2.7f);
 txt(TEXT("N"),Compass.X+Arrow.X*49*z,Compass.Y+Arrow.Y*49*z,17.f,white,true);
 const float step=Plan.Span>5500.?1000.f:Plan.Span>2300.?500.f:Plan.Span>940.?200.f:Plan.Span>475.?100.f:50.f;
 const float length=(float)(step*B.Y/Plan.Span);
 const float px=x0+18*z,py=y1-21*z;
 DrawRect(deep,px-10*z,py-37*z,length+24*z,54*z);
 DrawRect(white,px,py,length,2.5f*z);DrawRect(white,px,py-5*z,2*z,6*z);
 DrawRect(white,px+length,py-5*z,2*z,6*z);
 txt(FString::Printf(TEXT("%.0f m"),step),px,py-19*z,18.5f,white);
 FString Metric=TEXT("右键选取第一点");
 if(Plan.Ruler>0){
    const auto A=P(Plan.First.X,Plan.First.Y);
    const auto End=Plan.Ruler==1?Plan.Cursor:Plan.Second;
    const auto C=P(End.X,End.Y);
    if(In(A,5*z))mark(A.X,A.Y,8,gold);
    if(In(C,5*z))mark(C.X,C.Y,8,gold);
    if(In(A)&&In(C))vline(A,C,gold,2.5f);
    Metric=FString::Printf(TEXT("平面距离     %.1f m"),(End-Plan.First).Size());
 }
 txt(Metric,x0+20*z,y1+24*z,22.f,gold);
 txt(TEXT("© OpenStreetMap contributors   ·   ODbL    /    Copernicus Sentinel 2026"),x0+20*z,y1+57*z,16.f,pale);
 txt(TEXT("模型示意    ·    不用于导航"),x1-240*z,y1+42*z,19.f,pale);
}
