#include "AtlasFly.h"
#include "Passenger.h"
#include "Engine/Engine.h"
#include "Engine/Font.h"
#include "Engine/Canvas.h"
#include "CanvasItem.h"
#include "Styling/CoreStyle.h"
#include "GameFramework/PlayerController.h"

void AAtlasHud::PassengerOverlay(AAtlasFly* Cam)
{
 using namespace Passenger;
 auto& R=*Cam->Walk;
 if(!R.Menu&&!R.Outside()&&!R.Floors.IsValidIndex(R.Here))return;
 const float W=Canvas->SizeX,H=Canvas->SizeY;
 const float Z=AAtlasFly::UiScale(W,H);
 if(Z<=0.f)return;
 const V2 Top=AAtlasFly::DirectoryOrigin(W,H);
 const FLinearColor Deep(.004f,.013f,.026f,.962f),Fog(.007f,.023f,.041f,.801f),Pale(.542f,.682f,.761f),Mint(.117f,.832f,.754f),Gold(1.f,.664f,.16f),White(.975f,.992f,1.f);

 auto Text=[&](const FString& S,double X,double Y,float Height,FLinearColor Color,bool Centre=false){
    auto Font=FCoreStyle::GetDefaultFontStyle(Height>=25.f?TEXT("Bold"):TEXT("Regular"),FMath::Max(8.f,FMath::RoundToFloat(Height*Z*.677f)));
    FCanvasTextItem Label(V2(FMath::RoundToDouble(X),FMath::RoundToDouble(Y)),FText::FromString(S),Font,Color);
    Label.Font=GEngine->GetMediumFont();Label.bCentreX=Centre;Label.bCentreY=true;Canvas->DrawItem(Label);
 };
 auto Box=[&](double X,double Y,double DX,double DY,FLinearColor C){
    DrawRect(C,Top.X+X*Z,Top.Y+Y*Z,DX*Z,DY*Z);
 };
 auto Label=[&](const FString& S,double X,double Y,float Height,FLinearColor Color,bool Centre=false){
    Text(S,Top.X+X*Z,Top.Y+Y*Z,Height,Color,Centre);
 };
 auto Segment=[&](V2 A,V2 B,FLinearColor C,float Thickness){
    DrawLine(Top.X+A.X*Z,Top.Y+A.Y*Z,Top.X+B.X*Z,Top.Y+B.Y*Z,C,Thickness*Z);
 };
 if(R.Menu||R.Map){
    DrawRect(FLinearColor(.001f,.004f,.009f,.667f),0,0,W,H);
    Box(0,0,1280,802,Deep);
    Box(0,0,1280,3,Mint);
    if(R.Map&&R.Air.SeatChart&&R.Air.Open()){
       const auto& B=R.Air;
       const auto& D=B.Paths[B.Active];
       const int32 TopIndex=B.TopRow;
       const int32 Last=FMath::Min(TopIndex+FBoarding::PageRows,D.Rows.Num());
       const auto& Mark=D.Rows[B.MarkRow];
       const auto Selected=Mark.Seat(B.MarkSeat);
       const FLinearColor Sky(.041f,.253f,.329f),Blocked(.075f,.113f,.146f),Card(.014f,.046f,.076f),Line(.048f,.125f,.173f);
       Label(TEXT("客舱选座"),31,44,32,White);
       Label(D.Flight+TEXT("     /     ")+D.Plane,233,45,22,Mint);
       Label(TEXT("C    返回漫游"),1096,44,21,Pale);
       Box(28,87,776,624,Card);
       Box(87,126,656,533,FLinearColor(.008f,.026f,.045f));
       Box(87,126,3,533,Line);Box(740,126,3,533,Line);
       Label(TEXT("机头     /     FRONT"),416,106,17,Pale,true);
       Label(TEXT("机尾     /     REAR"),416,683,17,Pale,true);
       const double Scale=D.Wide()?(D.Radius>2.78?123.:129.):191.;
       for(double Centre:D.Aisles){
          double X=418.+Centre*Scale;
          for(int J=0;J<23;++J)Box(X-1.,135.+J*22.5,2.,10.,Line);
       }
       for(int I=TopIndex;I<Last;++I){
          const auto& Row=D.Rows[I];
          double Y=D.SeatSlot(I,0,TopIndex).Y;
          const auto Number=FString::FromInt(Row.Number);
          Label(Number,58,Y,18,I==B.MarkRow?Mint:Pale,true);
          Label(Number,773,Y,18,I==B.MarkRow?Mint:Pale,true);
          Box(91,Y-9,4,18,Mint*.45f);Box(735,Y-9,4,18,Mint*.45f);
          for(int J=0;J<Row.X.Num();++J){
             V2 C=D.SeatSlot(I,J,TopIndex);
             const bool Free=D.BoardingAisle(I,J)>=0;
             const bool Marked=I==B.MarkRow&&J==B.MarkSeat;
             const bool Current=I==B.GoalRow&&J==B.GoalSeat;
             const bool Hover=B.Hot==I*16+J;
             const FLinearColor Tint=Marked?Mint:!Free?Blocked:Hover?FLinearColor(.086f,.447f,.517f):Sky;
             Box(C.X-17,C.Y-16,34,28,Tint);
             Box(C.X-18,C.Y+13,36,4,Current?Gold:Tint*.75f);
             Box(C.X-21,C.Y-9,3,15,Tint);Box(C.X+18,C.Y-9,3,15,Tint);
             Label(Free?Row.Letters.Mid(J,1):TEXT("×"),C.X,C.Y-2,18,Marked?Deep:Free?White:Pale,true);
          }
       }
       Box(826,87,426,624,Card);
       Label(TEXT("浦东  PVG     /     ")+D.IATA+TEXT("  ")+D.City,851,122,23,White);
       Label(D.Clock+TEXT("     登机口  ")+D.Key+TEXT("     当前座位  ")+B.GoalCode(),851,164,19,Pale);
       Box(851,194,376,1.5,Line);
       Label(TEXT("已选座位"),852,229,19,Pale);
       Label(Selected,851,284,51,Mint);
       double Gap=1.e6;
       for(double A:D.Aisles)Gap=FMath::Min(Gap,FMath::Abs(A-Mark.X[B.MarkSeat]));
       const TCHAR* Kind=(B.MarkSeat==0||B.MarkSeat==Mark.X.Num()-1)?TEXT("靠窗"):Gap<.72?TEXT("靠过道"):TEXT("中间座");
       Label(FString(Kind)+(D.Wide()?(D.BoardingAisle(B.MarkRow,B.MarkSeat)==0?TEXT("    左侧过道"):TEXT("    右侧过道")):TEXT("    单通道")),984,282,22,White);
       Box(851,329,376,1.5,Line);
       auto KeyItem=[&](double X,double Y,const FLinearColor& Col,const FString& Word){
          Box(X,Y-7,14,14,Col);Label(Word,X+26,Y,18,Pale);
       };
       KeyItem(852,369,Sky,TEXT("可选"));KeyItem(1046,369,Mint,TEXT("已选"));
       KeyItem(852,406,Gold,TEXT("当前座位"));KeyItem(1046,406,Blocked,TEXT("占用或受阻"));
       Label(TEXT("选座后沿过道步行入座"),852,461,20,White);
       Label(TEXT("途中按 WASD 随时接管"),852,494,18,Pale);
       Label(FString::Printf(TEXT("第 %d – %d 排    /    共 %d 排"),TopIndex+1,Last,D.Rows.Num()),1039,543,20,Mint,true);
       Box(851,571,179,60,Line);Box(1046,571,182,60,Line);
       Label(TEXT("上一页"),940,600,21,White,true);Label(TEXT("下一页"),1137,600,21,White,true);
       Box(851,647,377,59,Mint);Label(TEXT("确认    /    ")+Selected,1039,676,23,Deep,true);
       Label(TEXT("单击座位或方向键选择     /     回车确认     /     滚轮与 PgUp、PgDn 浏览各排"),32,753,19,Pale);
       return;
    }
    Label(R.Map?(R.Air.Open()?TEXT("登机路线"):TEXT("本层平面")):TEXT("航站楼内"),32,44,32,White);
    if(R.Map)Label(R.Header,250,46,22,Mint);
    Label(R.Map?TEXT("M    返回漫游"):R.Finding?TEXT("Esc  结束搜索"):TEXT("G    返回漫游"),1096,44,21,Pale);
    if(R.Menu){
       Box(212,16,436,59,R.Finding?FLinearColor(.012f,.116f,.134f):FLinearColor(.022f,.056f,.081f));
       if(R.Finding){
          Label(R.Query.IsEmpty()?FString(TEXT("输入编号或英文简称")):R.Query+TEXT("  |"),237,46,23,White);
          Label(TEXT("×"),617,44,28,Mint,true);
          Label(FString::Printf(TEXT("%d 个地点"),R.MenuItems.Num()),685,45,21,Pale);
          Label(TEXT("Ctrl+V 粘贴   Del 清空"),831,45,18,Mint);
       }else{
          Label(TEXT("F3   查找登机口、转盘、设施"),238,46,21,Mint);
          if(R.Group!=8)Label(TEXT("上海浦东国际机场     /     PVG"),702,46,21,Pale);
       }
       if(R.Group==8&&!R.Finding){
          Box(694,16,334,59,FLinearColor(.017f,.144f,.154f));
          Label(TEXT("Q   ‹"),711,46,20,Mint);
          Label(R.FacilityLabels[R.FacilityFilter],861,46,21,White,true);
          Label(TEXT("›   E"),964,46,20,Mint);
       }
       for(int32 I=0;I<10;++I){
          bool Mark=I==R.Group&&!R.Finding;
          Box(25+I*123,84,120,51,Mark?FLinearColor(.018f,.218f,.247f):FLinearColor(.022f,.051f,.074f));
          Label(FString::Printf(TEXT("%d   %s"),I,*R.Sections[I]),84+I*123,109,21,Mark?White:Pale,true);
       }
       int32 Page=FMath::Max(0,R.Item/36);
       for(int32 I=0;I<36;++I){
          int32 Local=Page*36+I;
          if(!R.MenuItems.IsValidIndex(Local))break;
          int32 Ref=R.MenuItems[Local];
          const auto& D=R.Spots[Ref];
          bool Selected=Local==R.Item;
          const int32 X=25+(I/12)*410,Y=162+(I%12)*45;
          if(Selected)Box(X,Y,402,44,FLinearColor(.023f,.192f,.194f,.931f));
          else if(I%2==0)Box(X,Y,402,44,FLinearColor(.025f,.061f,.083f,.46f));
          if(Ref==R.Current)Box(X,Y+6,3,33,Gold);
          Label(R.MenuTags[Ref],X+13,Y+21,17,Selected?White:Mint);
          const auto* Flight=D.Kind==TEXT("gate")?R.Air.Paths.FindByPredicate([Ref](const auto& P){return P.Destination==Ref;}):nullptr;
          if(Flight){
             Label(D.Name,X+95,Y+21,19,Selected?White:Pale);
             Label(Flight->Flight+TEXT("    ")+Flight->IATA,X+224,Y+21,17,Selected?White:Mint);
             Box(X+389,Y+16,4,11,Mint);
          }else Label(D.Name,X+95,Y+21,D.Name.Len()>18?15:D.Name.Len()>15?17:21,Selected?White:Ref==R.Current?Gold:Pale);
       }
       if(R.MenuItems.IsEmpty()){
          Label(TEXT("没有匹配的旅客地点"),640,335,28,White,true);
          Label(TEXT("可输入 BOARD、G171、MU1001、BAG28 或 WC"),640,394,23,Mint,true);
          Label(TEXT("按 Del 清空输入，Esc 返回分类目录"),640,442,20,Pale,true);
       }else if(R.Finding&&R.Query.IsEmpty()){
          Label(TEXT("BOARD    可登机航班         C75    登机口         BAG28    转盘         DOOR7    出发门"),640,545,22,Mint,true);
          Label(TEXT("WC    卫生间         FOOD    餐饮         BABY    母婴室         REST    休息区"),640,593,20,Pale,true);
       }
       Label(R.Finding?TEXT("方向键选择    /    回车直达    /    滚轮翻页"):TEXT("数字分类    /    方向键选择    /    回车或点击直达    /    滚轮翻页"),34,752,19,Pale);
       Box(632,720,160,58,FLinearColor(.019f,.176f,.184f));
       Label(R.Indoors()?TEXT("空格  步行引导"):TEXT("回车  直达"),712,749,20,Mint,true);
       if(R.MenuItems.IsValidIndex(R.Item)){
          const auto& SelectedSpot=R.Spots[R.MenuItems[R.Item]];
          Label(FString::Printf(TEXT("P%d"),SelectedSpot.Shot),873,730,16,Mint,true);
       }
       int Count=(R.MenuItems.Num()+35)/36;
       if(Count>1){
          Box(956,720,140,58,FLinearColor(.023f,.076f,.104f));Box(1112,720,140,58,FLinearColor(.023f,.076f,.104f));
          Label(TEXT("上一页"),1025,749,21,Mint,true);Label(TEXT("下一页"),1182,749,21,Mint,true);
       }
       if(Count>0)Label(FString::Printf(TEXT("%d   /   %d"),Page+1,Count),873,763,18,White,true);
       return;
    }
    const auto& F=R.Floors[R.Here];
    Box(27,85,1226,605,FLinearColor(.011f,.031f,.051f));
    const V2 Origin(641.,386.);
    double Scale=3.17*R.Zoom;
    auto XY=[&](V2 P){auto T=P-R.MapFocus;return Origin+V2(T.X,-T.Y)*Scale;};
    auto Within=[](V2 P,double Border=0.){return P.X>=27.+Border&&P.X<=1253.-Border&&P.Y>=85.+Border&&P.Y<=690.-Border;};
    auto Clip=[&](V2 A,V2 B,FLinearColor C,float Weight){
       V2 AB=B-A;double S=0.,T=1.;
       auto Cut=[&](double U,double V){
          if(FMath::Abs(U)<.00001)return V>=0.;
          double W0=V/U;
          if(U>0.)T=FMath::Min(T,W0);else S=FMath::Max(S,W0);
          return S<=T;
       };
       if(Cut(-AB.X,A.X-27.)&&Cut(AB.X,1253.-A.X)&&Cut(-AB.Y,A.Y-85.)&&Cut(AB.Y,690.-A.Y))
          Segment(A+AB*S,A+AB*T,C,Weight);
    };
    for(const auto& E:F.Contour)Clip(XY(E.A),XY(E.B),Pale,2.f);
    int32 StartY=FMath::FloorToInt((R.MapFocus.Y-305./Scale)*.25);
    int32 EndY=FMath::FloorToInt((R.MapFocus.Y+305./Scale)*.25);
    for(int32 Y=StartY;Y<=EndY;++Y)if(auto* Chunk=F.Scan.Find(Y)){
       for(int32 Id:*Chunk){
          auto& E=F.Edges[Id];
          if(Y>StartY&&FMath::FloorToInt(FMath::Min(E.A.Y,E.B.Y)*.25)<Y)continue;
          auto A=XY(E.A),B=XY(E.B);
          if(FMath::Max(A.X,B.X)<27.||FMath::Min(A.X,B.X)>1253.||(A-B).SizeSquared()<.65)continue;
          Clip(A,B,FLinearColor(.172f,.341f,.418f),1.17f);
       }
    }
    for(int32 Id:F.Tracks)Clip(XY(R.Tracks[Id].A),XY(R.Tracks[Id].B),FLinearColor(.068f,.596f,.702f),2.25f);
    if(R.Guide.Target>=0&&R.Guide.Level==R.Here){
       auto& Line=R.Guide.Line;
       for(int32 K=1;K<Line.Num();++K){
          V2 A=XY(K==1?R.Pos:Line[K-1]),B=XY(Line[K]);
          Clip(A,B,Deep,8.1f);Clip(A,B,Mint,4.63f);
       }
       if(Line.Num()){
          V2 E=XY(Line.Last());
          if(Within(E,10))Box(E.X-8,E.Y-8,16.,16.,Gold);
       }
       Label(TEXT("引导   ")+R.Spots[R.Guide.Target].Name,738,722,19,Mint);
    }
    if(R.Air.Open()){
       const auto& D=R.Air.Paths[R.Air.Active];
       for(const auto& L:D.Lanes){
          Clip(XY(L.A.P),XY(L.B.P),Deep,9.f);Clip(XY(L.A.P),XY(L.B.P),Mint,4.35f);
       }
       for(const auto& A:D.Rows)for(int J=0;J<A.X.Num();++J){
          auto P=XY(D.At(A.X[J],A.S));
          if(Within(P,3.)&&R.Zoom>1.54)Box(P.X-1.2,P.Y-1.2,2.4,2.4,A.Available.Contains(J)?Pale:Gold);
       }
       Label(D.Flight+TEXT("     ")+D.Plane+TEXT("     ")+D.Key,753,722,20,Mint);
    }
    for(int32 I:F.Doors){auto P=XY(R.Doors[I].P);if(Within(P,6))Box(P.X-4.1,P.Y-4.1,8.2,8.2,Gold);}
    TArray<FBox2D> Bounds;
    Bounds.Add(FBox2D(Origin-V2(21,21),Origin+V2(21,21)));
    auto NameAt=[&](const FString& T,V2 P,FLinearColor C,int32 Span){
       if(!Within(P,17)||P.X<31+Span||P.X>1247-Span)return;
       FBox2D B(P-V2(Span+3,14),P+V2(Span+3,14));
       for(auto& B0:Bounds)if(B0.Intersect(B))return;
       Bounds.Add(B);
       Box(P.X-Span,P.Y-12,Span*2,24,Deep);Label(T,P.X,P.Y,17,C,true);
    };
    if(R.Air.Open()){
       const auto& D=R.Air.Paths[R.Air.Active];
       auto ActivePoint=[&](V2 A,const FString& T,float Offset,int Span,FLinearColor Color){
          const auto P=XY(A);
          if(!Within(P,9.))return;
          Box(P.X-6.,P.Y-6.,12.,12.,Deep);
          Box(P.X-4.,P.Y-4.,8.,8.,Color);
          NameAt(T,P+V2(0.,Offset),Color,Span);
       };
       ActivePoint(D.Bridge[0].P,D.Key+TEXT("  登机口"),-32.f,64,Mint);
       ActivePoint(D.Bridge.Last().P,TEXT("前舱门  L1"),-32.f,56,White);
       const auto& Row=D.Rows[R.Air.GoalRow];
       ActivePoint(D.At(Row.X[R.Air.GoalSeat],Row.S),TEXT("座位  ")+R.Air.GoalCode(),33.f,50,Gold);
    }
    for(int32 I:F.Doors)NameAt(R.Doors[I].Name,XY(R.Doors[I].P)+V2(0.,-21.),Gold,103);
    for(int32 I=0;I<R.Spots.Num();++I){
       auto& S=R.Spots[I];
       if(S.Floor!=R.Here||S.Kind==TEXT("view")||S.Kind==TEXT("transfer")||S.Kind==TEXT("arrivegate"))continue;
       auto P=XY(S.Pos);if(!Within(P,4))continue;
       Box(P.X-2.5,P.Y-2.5,5.,5.,Mint);
       FString Name=S.Name;
       if(S.Kind==TEXT("gate")||S.Kind==TEXT("belt"))Name=Name.Replace(TEXT(" 登机口"),TEXT("")).Replace(TEXT(" 号行李转盘"),TEXT(""));
       NameAt(Name,P+V2(0.,-17.),Mint,FMath::Clamp(6+Name.Len()*8,19,142));
    }
    auto P=XY(R.Pos);
    if(Within(P,19)){
       double A=FMath::DegreesToRadians(Cam->GetActorRotation().Yaw);
       V2 U(FMath::Sin(A),-FMath::Cos(A)),V(U.Y,-U.X);
       for(int S:{-1,1}){
           Segment(P-U*10.+V*(8.*S),P+U*16.,White,3.8f);
           Segment(P-U*10.+V*(8.*S),P-U*3.,White,3.8f);
       }
    }
    Label(TEXT("北  N"),1203,112,21,White,true);
    Label(TEXT("白色箭头为当前位置"),42,722,19,White);
    if(R.Air.Open()){
       Label(TEXT("目标座位   ")+R.Air.GoalCode(),295,722,19,Gold);
       Label(TEXT("C   客舱选座"),510,722,19,Mint);
    }else{
       Label(TEXT("黄点为楼层连接"),295,722,19,Gold);
       Label(TEXT("青点为旅客设施"),494,722,19,Mint);
    }
    Label(TEXT("滚轮缩放    /    拖动平移    /    空格回正    /    Tab  观景点"),42,763,19,Pale);
    Label(TEXT("模型示意   ·   不用于实际导航"),937,764,17,Pale);
    double Unit=5.;
    for(const double Length:{10.,20.,50.,100.,200.})if(Length*Scale<=121.)Unit=Length;
    Box(1223-Unit*Scale,724,Unit*Scale,2.3,White);
    Label(FString::Printf(TEXT("%.0f m"),Unit),1199,709,16,White,true);
    return;
 }
 if(R.Fade>0.)DrawRect(FLinearColor(.004f,.012f,.023f,R.Fade),0,0,W,H);
 if(!Cam->Info)return;
 if(R.Help){
    DrawRect(Deep,33*Z,29*Z,476*Z,563*Z);DrawRect(Mint,33*Z,29*Z,4*Z,563*Z);
    if(R.Outside()){
       Text(TEXT("室外漫游    /    PVG"),58*Z,74*Z,27,White);
       const TCHAR* FieldRows[]={
          TEXT("W A S D   行走       鼠标   环顾"),
          TEXT("Shift   冲刺     Ctrl   慢行     空格   跳跃"),
          TEXT("右键   观察近处       R   回到落地点"),
          TEXT("V   原地起飞或降落       Q   加快下落"),
          TEXT("飞行时 E 上升，Q 下降，滚轮调速"),
          TEXT("M   全场地图       Shift + 左键落地"),
          TEXT("Shift + B   跑道       G   外景机位"),
          TEXT("F3   搜索旅客地点，回车直达"),
          TEXT("L   时段       F   画质       J   声音"),
          TEXT("F8   隐藏界面       F9   截图"),
          TEXT("Home   机场全景       Esc   漫游设置")};
       for(int32 I=0;I<UE_ARRAY_COUNT(FieldRows);++I)Text(FieldRows[I],60*Z,(124+36*I)*Z,20.5f,Pale);
       Text(TEXT("从 T1、T2 三层出发门可步行进出"),60*Z,523*Z,20.5f,Mint);
       Text(TEXT("H   收起帮助"),60*Z,559*Z,20.5f,Pale);
       return;
    }
    if(R.Air.Open()){
       Text(TEXT("登机与客舱    /    ")+R.Air.GoalCode(),58*Z,74*Z,27,White);
       const TCHAR* Keys[]={
         TEXT("W A S D    行走    鼠标    环顾"),
         TEXT("Shift    快走    Ctrl    慢行    空格    跳跃"),
         TEXT("按住右键    观察近处"),
         TEXT("T    自动走到座位或暂停"),
         TEXT("M    廊桥和客舱路线"),
         TEXT("C    选座    方向键选择    回车确认"),
         TEXT("Q    切换本排可达的空位"),
         TEXT("E    坐下或起身"),
         TEXT("X    沿廊桥返回候机区"),
         TEXT("R    回到登机口    V    原地起降"),
         TEXT("F3    搜索航班号或输入 BOARD")};
       for(int32 I=0;I<UE_ARRAY_COUNT(Keys);++I)Text(Keys[I],60*Z,(124+36*I)*Z,20.5f,Pale);
       Text(TEXT("F10   下一航班    Shift + F10   手动登机"),60*Z,523*Z,19.5f,Mint);
       Text(TEXT("H    收起帮助"),60*Z,559*Z,20.f,Pale);
       return;
    }
    Text(TEXT("旅客漫游    /    PVG"),58*Z,74*Z,27,White);
    const TCHAR* Rows[]={TEXT("W A S D     行走       鼠标    环顾"),TEXT("Shift    冲刺     Ctrl    慢行     空格    跳跃"),TEXT("右键    观察近处       R    回到当前起点"),TEXT("E    乘梯、捷运或坐下休息"),TEXT("M    地图与观景点       G    地点目录"),TEXT("1   2    航站楼       3   4    卫星厅"),TEXT("5   6    到达厅       7    交通中心"),TEXT("8   鲸骨展    9   捷运站    F9   截图"),TEXT("L  时段    F  画质    J  声音    P  广播"),TEXT("V   原地起降   Shift+B   跑道   F8   隐藏"),TEXT("F4 至 F7   捷运     加按 Ctrl  送到机舱")};
    for(int32 I=0;I<UE_ARRAY_COUNT(Rows);++I)Text(Rows[I],60*Z,(124+36*I)*Z,20.5f,Pale);
    Text(TEXT("目录空格引导    T 自动步行    N 取消"),60*Z,523*Z,20.5f,Mint);
    Text(TEXT("F3  搜索    F10  登机    C  选座    X  返回"),60*Z,559*Z,20.5f,Pale);
 }else{
    double Width=FMath::Max(295.,117.+R.Header.Len()*18.);
    DrawRect(Fog,27*Z,26*Z,Width*Z,51*Z);DrawRect(Mint,27*Z,26*Z,3*Z,51*Z);
    Text(TEXT("PVG"),47*Z,51*Z,22,Mint);
    Text(R.Header,111*Z,51*Z,20,White);
 }
 FString Prompt;
 bool Near=false;
 const auto& G=R.Guide;
 if(R.Indoors()&&G.Target>=0&&R.Riding<0&&!R.Help){
    const auto& F=R.Floors[R.Here];
    double X=W-462*Z;
    DrawRect(Fog,X,26*Z,434*Z,91*Z);
    DrawRect(Mint,X,26*Z,3*Z,91*Z);
    auto& Goal=R.Spots[G.Target];
    Text(R.MenuTags[G.Target]+TEXT("   ")+Goal.Name,X+82*Z,51*Z,21,White);
    FString Next=G.Pending?TEXT("正在计算步行路线"):G.Leg>=0?R.Doors[G.Leg].Name:TEXT("目的地");
    if(!G.Pending)Next=FString::Printf(TEXT("%.0f m     %s"),G.Distance,*Next);
    Text(Next,X+82*Z,88*Z,19,Mint);
    Text(TEXT("N 取消"),X+369*Z,89*Z,16,Pale);
    DrawRect(Fog,X+125*Z,120*Z,309*Z,38*Z);
    Text(G.Following?TEXT("自动步行中    T 或 WASD 接管"):TEXT("T    沿引导路线自动步行"),X+280*Z,139*Z,17,Mint,true);
    if(G.Level==R.Here&&G.Line.Num()>1){
       V2 Forward=G.Line[1]-R.Pos;
       for(int32 K=2;K<G.Line.Num()&&Forward.SizeSquared()<.42;++K)Forward=G.Line[K]-R.Pos;
       const double Angle=FMath::Atan2(Forward.X,Forward.Y)-FMath::DegreesToRadians(Cam->GetActorRotation().Yaw);
       V2 D(FMath::Sin(Angle),-FMath::Cos(Angle)),L(D.Y,-D.X),P(X+43.*Z,72.*Z);
       for(int Side:{-1,1}){
          V2 A=P+D*(21.*Z),B=P+(L*(Side*14.)-D*12.)*Z,C=P-D*(5.*Z);
          DrawLine(A.X,A.Y,B.X,B.Y,Gold,3.65*Z);DrawLine(B.X,B.Y,C.X,C.Y,Gold,3.31*Z);
       }
       // Keep the chevrons close and on a visible run. Never reveal turns behind a partition.
       if(PlayerOwner&&Forward.Size()>.06){
          V2 Start=R.Pos;
          double Lead=2.24,Total=0.;
          auto ProjectFloor=[&](V2 V,V2& UV){
             return PlayerOwner->ProjectWorldLocationToScreen(FVector(100.*V.Y,100.*V.X,100.*(F.Z+.071)),UV,true)
                    &&UV.X>0.&&UV.X<W&&UV.Y>121*Z&&UV.Y<H-6.*Z;
          };
          for(int32 I=1;I<G.Line.Num()&&Total<15.;++I){
             V2 End=G.Line[I];double Span=(End-Start).Size();
             if(Span<.001){Start=End;continue;}
             V2 U=(End-Start)/Span,V(U.Y,-U.X);
             for(;Lead<Span&&Lead+Total<15.;Lead+=2.555){
                V2 At=Start+Lead*U;
                if(!F.Clear(R.Pos,At)){Total=20.;break;}
                V2 A,B,C;
                if(!ProjectFloor(At+U*.34,A)||!ProjectFloor(At-U*.18+V*.291,B)||!ProjectFloor(At-U*.18-V*.291,C))continue;
                const double Thickness=Z*FMath::Clamp(21./(Lead+Total),2.05,6.42);
                for(auto Tip:{B,C}){
                    DrawLine(A.X,A.Y,Tip.X,Tip.Y,Fog,Thickness+1.93*Z);
                    DrawLine(A.X,A.Y,Tip.X,Tip.Y,Mint,Thickness);
                }
             }
             Total+=Span;Lead-=Span;Start=End;
          }
       }
    }
 }
 if((R.Air.Open()||R.Air.Nearby())&&!R.Help&&!R.Guide.Following&&R.Riding<0&&R.Seat<0){
    const auto& B=R.Air;
    const auto& P=B.Paths[B.Open()?B.Active:B.Near];
    const double X=W-392*Z;
    DrawRect(Deep,X,26*Z,364*Z,142*Z);
    DrawRect(Mint,X,26*Z,4*Z,142*Z);
    DrawRect(FLinearColor(.042f,.103f,.145f,.93f),X+4*Z,26*Z,360*Z,37*Z);
    Text(P.Flight+TEXT("    /    ")+P.Plane,X+19*Z,44*Z,18.5f,Mint);
    Text(P.Clock,X+291*Z,44*Z,17,Pale);
    Text(TEXT("PVG"),X+20*Z,88*Z,27,White);
    DrawRect(Pale,X+83*Z,88*Z,49*Z,1.57*Z);
    DrawLine(X+129*Z,87*Z,X+122*Z,82*Z,Mint,2.1*Z);
    Text(P.IATA+TEXT("   ")+P.City,X+147*Z,88*Z,23,White);
    DrawRect(FLinearColor(.146f,.248f,.296f,.688f),X+19*Z,110*Z,326*Z,1.18*Z);
    Text(TEXT("登机口   ")+P.Key,X+20*Z,138*Z,19,Gold);
    const FString Code=B.GoalCode();
    Text(TEXT("座位  ")+Code,X+146*Z,138*Z,19,White);
    Text(B.Open()&&B.Validated?TEXT("已核验"):TEXT("登机中"),X+275*Z,138*Z,18,Mint);
    if(B.Open()&&!B.Outward&&B.WelcomeTime>=0.&&B.WelcomeTime<3.48){
       const float K=FMath::Clamp(FMath::Min(B.WelcomeTime*6.6,(3.48-B.WelcomeTime)*3.4),0.,1.);
       DrawRect(FLinearColor(.005f,.018f,.029f,.839f*K),W*.5f-217*Z,H-184*Z,434*Z,53*Z);
       Text(TEXT("乘务员"),W*.5f-193*Z,H-158*Z,18,FLinearColor(.117f,.832f,.754f,K));
       Text(TEXT("您好，欢迎登机。请往里走。"),W*.5f-102*Z,H-158*Z,21,FLinearColor(1.f,1.f,1.f,K));
    }
    Prompt=B.Instruction();Near=!B.Open()||B.Seated||B.AtRow>=0;
 }else if(R.Riding>=0){
    const auto& D=R.Doors[R.Riding];
    if(D.Kind==TEXT("train")){
       const FString From=R.Floors[D.From].Id.Left(2),To=R.Floors[D.To].Id.Left(2);
       const bool Depart=R.Travel<D.Lead,Arrived=R.Travel>=D.Duration-D.Lead;
       const bool Braking=R.Travel>D.Duration-9.;
       const FString Stage=Depart?TEXT("车门关闭"):Arrived?TEXT("到站开门"):Braking?TEXT("即将到站"):TEXT("行驶中");
       const auto Hue=D.Extra==TEXT("西线")?FLinearColor(.21f,.711f,1.f):Gold;
       const float C=W*.5f;
       DrawRect(Deep,C-330*Z,H-151*Z,660*Z,115*Z);
       DrawRect(Hue,C-330*Z,H-151*Z,5*Z,115*Z);
       Text(D.Extra+TEXT("    /    ")+(D.Flow==2?TEXT("国际及地区"):TEXT("国内")),C-301*Z,H-122*Z,19,Hue);
       Text(Stage,C,H-122*Z,21,White,true);
       Text(R.Shuttle.Fast?TEXT("4×  加速中"):TEXT("按住 Shift 加速"),C+169*Z,H-122*Z,17,Pale);
       Text(From,C-282*Z,H-76*Z,29,White,true);
       Text(To,C+282*Z,H-76*Z,29,White,true);
       DrawRect(Pale,C-239*Z,H-76*Z,478*Z,3*Z);
       DrawRect(Hue,C-239*Z,H-76*Z,478*Z*R.Shuttle.Progress,4*Z);
       const float TrainX=C+(-239+478*R.Shuttle.Progress)*Z;
       DrawRect(Deep,TrainX-10*Z,H-85*Z,20*Z,21*Z);
       DrawRect(Hue,TrainX-7*Z,H-82*Z,14*Z,15*Z);
    }else{
       Prompt=TEXT("前往    ")+D.Name;
       if(D.Extra.StartsWith(TEXT("APM")))Prompt+=R.Shuttle.Fast?TEXT("     4× 加速中"):TEXT("     按住 Shift 加速");
       DrawRect(Deep,W*.5f-249*Z,H-55*Z,498*Z,4*Z);
       DrawRect(Mint,W*.5f-249*Z,H-55*Z,498*Z*FMath::Clamp(R.Travel/D.Duration,0.,1.),4*Z);
    }
 }else if(R.Seat>=0){
    if(!R.Standing&&R.Rest>=1.)Prompt=TEXT("E    起身      鼠标  环顾      F8  隐藏界面");
 }else if(R.Guide.Following){
    if(R.Guide.Leg>=0&&R.Guide.Distance<3.)Prompt=R.Doors[R.Guide.Leg].Name;
 }else if(R.Nearby>=0){
    const auto& D=R.Doors[R.Nearby];
    Prompt=(D.Kind==TEXT("train")?TEXT("E    乘车前往  "):D.Extra.StartsWith(TEXT("APM"))?TEXT("E    乘扶梯  "):TEXT("E    "))+D.Name;Near=true;
 }
 else if(R.Outside()&&R.Airborne&&!R.Body.Jumping&&R.Body.Z>5.)Prompt=TEXT("按住 Q 加快下落    /    V 恢复飞行");
 else if(R.ToastAge>0)Prompt=R.Toast;
 else if(R.Chair>=0&&!R.Help&&R.Speed<1.04){Prompt=TEXT("E    坐下休息");Near=true;}
 else if(R.Invite>0.&&!R.Help)Prompt=TEXT("WASD  行走    V  飞行    M  地图    F4 / F5  捷运    F10  登机    H  帮助");
 if(!Prompt.IsEmpty()){
    double Width=FMath::Clamp(64.+17.2*Prompt.Len(),282.,1180.);
    DrawRect(Fog,W*.5-Width*Z*.5,H-118*Z,Width*Z,57*Z);
    Text(Prompt,W*.5,H-89*Z,21,Near?Gold:White,true);
 }
}

