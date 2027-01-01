#include "WalkBoarding.h"
#include "Passenger.h"
#include "AtlasFly.h"
#include "Camera/CameraComponent.h"
#include "GameFramework/PlayerController.h"
#include "Components/StaticMeshComponent.h"
#include "Components/AudioComponent.h"
#include "Materials/Material.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Serialization/JsonSerializer.h"
#include "Misc/Paths.h"
#include "Misc/FileHelper.h"
#include "InputCoreTypes.h"
namespace Passenger
{
using FJList=TArray<TSharedPtr<FJsonValue>>;
static V2 PointXY(const FJList& A){return V2(A[0]->AsNumber(),A[1]->AsNumber());}
static FVector ToWorld(const V2& V,double Z){return FVector(V.Y*100.,V.X*100.,Z*100.);}
static double Direction(V2 D){return FMath::RadiansToDegrees(FMath::Atan2(D.X,D.Y));}
static double EaseAir(double A){A=FMath::Clamp(A,0.,1.);return A*A*(3.-2.*A);}
static double TurnAir(double A,double B,double T){return FMath::UnwindDegrees(A+FMath::FindDeltaAngleDegrees(A,B)*T);}
static V2 DirAir(double Yaw){double A=FMath::DegreesToRadians(Yaw);return V2(FMath::Sin(A),FMath::Cos(A));}

FBoardHit FBoardPath::Project(V2 P)const
{
 FBoardHit Best;
 for(int32 I=0;I<Lanes.Num();++I){
    const auto& L=Lanes[I];
    V2 U=L.B.P-L.A.P;
    double T=FMath::Clamp(((P-L.A.P)|U)/FMath::Max(1.e-10,U.SizeSquared()),0.,1.);
    V2 Ax=L.A.P+U*T;
    const double W=FMath::Lerp(L.A.Width,L.B.Width,T);
    V2 D=P-Ax;
    double Gap=D.Size();
    const double Dist=FMath::Max(0.,Gap-W);
    if(Dist>Best.Error+.000001 || (FMath::IsNearlyEqual(Dist,Best.Error,.000001)&&Gap>=Best.Dist))continue;
    Best={I,Ax,Dist<=0.?P:Ax+D*(W/Gap),FMath::Lerp(L.A.Z,L.B.Z,T),Dist,T,Gap};
 }
 return Best;
}
int32 FBoardPath::Stage(const FBoardHit& H)const
{
 if(!Lanes.IsValidIndex(H.Lane))return 0;
 if(H.Lane==Bridge.Num() && H.T>.23)return 4;
 return H.T>.83?Lanes[H.Lane].B.Stage:Lanes[H.Lane].A.Stage;
}
int32 FBoardPath::RowAt(V2 P)const
{
 const V2 Q=Local(P);
 double Gap=.63;
 int32 I=-1;
 for(int32 K=0;K<Rows.Num();++K){
    const auto& Row=Rows[K];
    double D=FMath::Abs(Row.S-Q.Y);
    if(D<Gap&&!Row.Available.IsEmpty()){I=K;Gap=D;}
 }
 return I;
}

bool FBoardPath::SeatClear(int32 Row,int32 Seat,double FromX)const
{
 if(!Rows.IsValidIndex(Row))return false;
 const auto& R=Rows[Row];
 if(!R.Available.Contains(Seat))return false;
 const double X=R.X[Seat];
 // Only offer seats reachable from this aisle. A passenger seated
 // between the aisle and an empty seat blocks the sidestep.
 if(Wide()&&((FromX<0.&&X>Aisles.Last())||(FromX>0.&&X<Aisles[0])))return false;
 for(int32 I=0;I<R.X.Num();++I){
    if(R.X[I]>FMath::Min(X,FromX)&&R.X[I]<FMath::Max(X,FromX)&&!R.Available.Contains(I))return false;
 }
 return true;
}
void FBoarding::Load(AAtlasFly& Fly,FWalk& Walk)
{
 FString Data;
 TSharedPtr<FJsonObject> Root;
 if(!FFileHelper::LoadFileToString(Data,*(FPaths::ProjectContentDir()/TEXT("PassengerData/PVG_Boarding.json")))||
    !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Data),Root)||!Root||Root->GetIntegerField(TEXT("version"))!=1){
    UE_LOG(LogTemp,Error,TEXT("PVG_BOARD missing boarding data"));return;
 }
 const auto& Cabins=Root->GetObjectField(TEXT("cabins"));
 const auto& Types=Root->GetObjectField(TEXT("types"));
 for(auto& Value:Root->GetArrayField(TEXT("paths"))){
    auto O=Value->AsObject();
    FBoardPath& P=Paths.AddDefaulted_GetRef();
    P.Key=O->GetStringField(TEXT("key"));P.Group=O->GetStringField(TEXT("group"));P.Ref=O->GetStringField(TEXT("stand"));
    P.Reader=O->GetIntegerField(TEXT("door"));P.Destination=Walk.ShotIndex.FindChecked(O->GetIntegerField(TEXT("shot")));
    P.Floor=Walk.Spots[P.Destination].Floor;
    P.Flight=O->GetStringField(TEXT("flight"));P.IATA=O->GetStringField(TEXT("iata"));
    P.City=O->GetStringField(TEXT("city"));P.Clock=O->GetStringField(TEXT("time"));
    auto C=Cabins->GetObjectField(P.Ref);
    auto Type=Types->GetObjectField(C->GetStringField(TEXT("type")));
    P.Plane=Type->GetStringField(TEXT("name"));P.Terminal=C->GetStringField(TEXT("site"));
    P.Nose=PointXY(C->GetArrayField(TEXT("nose")));
    P.Sill=C->GetNumberField(TEXT("sill"));P.Heading=C->GetNumberField(TEXT("yaw"));P.Radius=Type->GetNumberField(TEXT("r"));
    V2 Forward=DirAir(P.Heading);P.Right=V2(Forward.Y,-Forward.X);P.Back=-Forward;
    const auto Greeting=PointXY(C->GetArrayField(TEXT("attendant")));
    P.Greeter=P.At(Greeting.X,Greeting.Y);
    for(auto& Entry:O->GetArrayField(TEXT("nodes"))){
       const auto& A=Entry->AsArray();
       P.Bridge.Add({PointXY(A),A[2]->AsNumber(),A[3]->AsNumber(),int32(A[4]->AsNumber())});
    }
    // Two fixed-width segments through the opposing reader paddles.
    P.Bridge[0].Width=.216;
    const auto D=P.Bridge[1].P-P.Bridge[0].P;
    P.Lanes.Add({P.Bridge[0],{P.Bridge[0].P+D*.717,P.Bridge[0].Z,.214,0}});
    P.Lanes.Add({P.Lanes.Last().B,P.Bridge[1]});
    for(int32 I=2;I<P.Bridge.Num();++I)P.Lanes.Add({P.Bridge[I-1],P.Bridge[I]});
    TSet<FString> Busy;
    for(auto& S:C->GetArrayField(TEXT("occupied")))Busy.Add(S->AsString());
    for(auto& V:Type->GetArrayField(TEXT("rows"))){
       auto R=V->AsObject();auto& Entry=P.Rows.AddDefaulted_GetRef();
       Entry.Number=R->GetIntegerField(TEXT("n"));Entry.S=R->GetNumberField(TEXT("s"));Entry.Letters=R->GetStringField(TEXT("letters"));
       for(auto& X:R->GetArrayField(TEXT("x"))){
          int32 I=Entry.X.Add(X->AsNumber());
          if(!Busy.Contains(Entry.Seat(I)))Entry.Available.Add(I);
       }
    }
    for(auto& A:Type->GetArrayField(TEXT("aisles")))P.Aisles.Add(A->AsNumber());
    for(auto& A:Type->GetArrayField(TEXT("cross")))P.Cross.Add(A->AsArray()[0]->AsNumber());
    const double First=P.Cross[0],Last=P.Cross.Last();
    const double Left=P.Aisles[0],Right=P.Aisles.Last();
    P.Lanes.Add({P.Bridge.Last(),{P.At(Left,First),P.Sill,.248,4}});
    for(double X:P.Aisles)P.Lanes.Add({{P.At(X,First),P.Sill,.147,4},{P.At(X,Last),P.Sill,.147,4}});
    const double CrossLimit=Type->GetNumberField(TEXT("crossLimit"));
    for(double S:P.Cross){
        double Half=S==First?.197:.245;
        double Lo=S==First?Left:-CrossLimit;
        double Hi=S==First?(P.Wide()?Right+.182:.311):CrossLimit;
        P.Lanes.Add({{P.At(Lo,S),P.Sill,Half,4},{P.At(Hi,S),P.Sill,Half,4}});
    }
    for(bool Cabin:{true,false}){
        const auto& List=Cabin?Type->GetArrayField(TEXT("lights")):O->GetArrayField(TEXT("lights"));
        for(auto& V:List){
            const auto& A=V->AsArray();
            V2 XY=PointXY(A);
            const auto At=Cabin?P.At(XY.X,XY.Y):XY;
            double H=A[2]->AsNumber()+(Cabin?P.Sill:0.);
            auto Color=Cabin?FLinearColor(1.f,.885f,.781f):FLinearColor(.849f,.928f,1.f);
            P.Emitters.Add(Walk.Lamps.Add({ToWorld(At,H),Color,A[3]->AsNumber(),A[4]->AsNumber()}));
        }
    }
 }
 PrepareGuests(Walk);
 int Bodies=0,Faults=0;
 for(TActorIterator<AActor> It(Fly.GetWorld());It;++It){
    auto* M=It->FindComponentByClass<UStaticMeshComponent>();
    if(!M)continue;
    for(const FName& Tag:It->Tags){
       const FString S=Tag.ToString();
       if(!S.StartsWith(TEXT("PVGJet_")))continue;
       int32 K=FCString::Atoi(*S.Right(3));
       if(Paths.IsValidIndex(K)){Paths[K].Shell.Add(*It);It->SetActorHiddenInGame(true);++Bodies;}
    }
    auto* Mat=Cast<UMaterialInstanceDynamic>(M->GetMaterial(0));
    if(!Mat||!Mat->GetMaterial())continue;
    FString Name=Mat->GetMaterial()->GetName();
    if(Name.StartsWith(TEXT("M_Joint_"))||Name.StartsWith(TEXT("M_Terminal_")))Covers.AddUnique(Mat);
    if(Name==TEXT("M_WalkReader"))Reader=Mat;
    if(Name==TEXT("M_WalkPeople"))People=Mat;
 }
 for(const auto& P:Paths){
    if(P.Shell.Num()!=2||P.Bridge.Num()>17||P.Rows.Num()<8||P.Lanes.IsEmpty()||
       !Walk.Floors[P.Floor].Contains(P.Bridge[0].P)){
        UE_LOG(LogTemp,Warning,TEXT("PVG_BOARD reader check %s assemblies=%d"),*P.Key,P.Shell.Num());++Faults;
    }
 }
 UE_LOG(LogTemp,Display,TEXT("PVG_BOARD paths=%d components=%d covers=%d doors=%d faults=%d"),Paths.Num(),Bodies,Covers.Num(),Reader.IsValid(),Faults);
}
void FBoarding::Welcome(V2 Eye,double Dt)
{
 if(!Open()||!Validated)return;
 const auto& D=Paths[Active];
 const auto Offset=Eye-D.Greeter;
 const double Range=Offset.Size();
 if(WelcomeTime<0.){
    if(Outward||Range>3.14||D.Stage(Hit)<2)return;
    WelcomeTime=0.;
 }
 WelcomeTime+=Dt;
 const double Facing=FMath::FindDeltaAngleDegrees(D.Heading-58.,Direction(Offset));
 const double Focus=(1.-EaseAir((Range-2.66)/.81))*(1.-EaseAir((FMath::Abs(Facing)-66.)/39.));
 // Connect eye contact to a short nod with a slower rise than fall.
 const double TurnTo=Focus*FMath::DegreesToRadians(FMath::Clamp(Facing,-46.,46.));
 const double U=EaseAir((WelcomeTime-.235)/.409)*(1.-EaseAir((WelcomeTime-.742)/.574));
 const double OldTurn=Turn,OldBend=Bend;
 Turn=FMath::Lerp(Turn,TurnTo,1.-FMath::Exp(-Dt*6.19));
 Bend=U*Focus;
 if(People.IsValid()&&(FMath::Abs(Turn-OldTurn)>.000005||FMath::Abs(Bend-OldBend)>.000005))
    People->SetVectorParameterValue(TEXT("PVGGesture"),FLinearColor(Turn,Bend,0.f,0.f));
}
void FBoarding::OpenDoors(double Amount)
{
 Slide=Amount;
 if(Reader.IsValid())Reader->SetVectorParameterValue(TEXT("PVGSlide"),FLinearColor(Amount,0.f,0.f,1.f));
}
void FBoarding::Show(int32 Index)
{
 if(Shown==Index)return;
 ClearGuests();
 if(Paths.IsValidIndex(Shown))for(auto& A:Paths[Shown].Shell)if(A.IsValid())A->SetActorHiddenInGame(true);
 Shown=Index;
 WelcomeTime=-1.;Turn=Bend=0.;
 if(People.IsValid()){
    People->SetVectorParameterValue(TEXT("PVGGesture"),FLinearColor(0,0,0,0));
    if(Paths.IsValidIndex(Index)){
        const auto& F=Paths[Index];
        People->SetVectorParameterValue(TEXT("PVGHost"),FLinearColor(F.Greeter.X,F.Greeter.Y,F.Sill,0.f));
    }
 }
 OpenDoors(0.);
 if(!Paths.IsValidIndex(Index)){
    for(auto M:Covers)if(M.IsValid())M->SetVectorParameterValue(TEXT("PVGMax"),FLinearColor(0,0,0,0));
    return;
 }
 const auto& P=Paths[Index];
 StartGuests();
 for(auto& A:P.Shell)if(A.IsValid())A->SetActorHiddenInGame(false);
 auto Color=[](FVector V){return FLinearColor(V.X,V.Y,V.Z,1.f);};
 FBox Volume(ForceInit);
 for(const auto& B:P.Bridge)Volume+=FVector(B.P,B.Z);
 auto Point=[&](int32 K){const auto& B=P.Bridge[FMath::Min(K+1,P.Bridge.Num()-1)];return Color(FVector(B.P,B.Z));};
 if(Reader.IsValid())Reader->SetVectorParameterValue(TEXT("PVGReader"),Point(0));
 for(auto M:Covers)if(M.IsValid()){
    M->SetVectorParameterValue(TEXT("PVGMin"),Color(Volume.Min-FVector(5.,5.,8.4)));
    M->SetVectorParameterValue(TEXT("PVGMax"),Color(Volume.Max+FVector(5.,5.,9.)));
    for(int K=0;K<16;++K)M->SetVectorParameterValue(FName(*FString::Printf(TEXT("PVGLine%d"),K)),Point(K));
 }
}
void FBoarding::Clear()
{
 Show(-1);
 Active=Near=Choose=Row=Seat=AtRow=ContinueTo=-1;Chair=0;Choices.Reset();
 SeatChart=false;GoalRow=5;GoalSeat=0;Hot=-1;
 Hit=FBoardHit();Route.Reset();Lead.Reset();
 Scan=Slide=Rest=Pace=Jump=Look=Miles=0.;
 Seated=Standing=Validated=Inward=Outward=HasChoice=Stepping=false;
}

void FBoarding::Detect(FWalk& Walk)
{
 Near=-1;HasChoice=false;
 if(!Walk.Indoors()||Walk.Riding>=0||Walk.Seat>=0||Walk.Airborne||Open())return;
 double Best=9.19;
 for(int32 I=0;I<Paths.Num();++I){
    const auto& P=Paths[I];
    if(P.Floor!=Walk.Here)continue;
    V2 Entrance=P.Bridge[0].P,Delta=Walk.Pos-Entrance;
    V2 Facing=(P.Bridge[1].P-Entrance).GetSafeNormal();
    double Dist=Delta.Size();
    if(Dist>Best+.0001||FMath::Abs(Delta.X*Facing.Y-Delta.Y*Facing.X)>4.22||(Delta|Facing)>2.55)continue;
    if(Near>=0&&Paths[Near].Reader==P.Reader){
       HasChoice=true;
       if(I==Choose||(Choose<0&&Walk.Current==P.Destination))Near=I;
       continue;
    }
    Near=I;Best=Dist;HasChoice=false;
 }
 if(Choose>=0&&(!Nearby()||Paths[Choose].Reader!=Paths[Near].Reader))Choose=-1;
}
static bool QueueRoute(const FFloor& F,V2 From,const FBoardPath& P,TArray<V2>& Steps)
{
 Steps.Reset();
 const V2 End=P.Bridge[0].P;
 if(!F.Contains(End))return false;
 if(F.Clear(From,End)){Steps.Add(End);return true;}
 // Try the opening between the stanchions before searching the local queue.
 V2 Out=(End-P.Bridge[1].P).GetSafeNormal(),Side(Out.Y,-Out.X);
 for(double D:{2.26,2.75,3.27,4.,5.,5.64}){
    V2 Mid=End+Out*D;
    if(F.Contains(Mid)&&F.Clear(From,Mid)&&F.Clear(Mid,End)){Steps={Mid,End};return true;}
 }
 TArray<V2> Points={From};TArray<int32> Back={-1};TSet<FIntPoint> Seen;
 for(int32 I=0;I<Points.Num()&&I<2400;++I){
    V2 Q=Points[I];
    if(F.Clear(Q,End)){
       TArray<V2> Raw;
       for(int32 K=I;K>0;K=Back[K])Raw.Add(Points[K]);
       V2 At=From;
       while(Raw.Num()>0&&!F.Clear(At,End)){
          int32 K=0;
          while(K<Raw.Num()&&!F.Clear(At,Raw[K]))++K;
          if(K==Raw.Num())return false;
          Steps.Add(Raw[K]);At=Raw[K];Raw.SetNum(K);
       }
       Steps.Add(End);return true;
    }
    for(int Y=-1;Y<=1;++Y)for(int X=-1;X<=1;++X){
       if(!X&&!Y)continue;
       V2 R=Q+(Out*Y+Side*X)*.334;
       FIntPoint Cell(FMath::RoundToInt((R.X-From.X)*3.),FMath::RoundToInt((R.Y-From.Y)*3.));
       if(Seen.Contains(Cell)||V2::Distance(R,End)>12.6)continue;
       if(!F.Contains(R)||!F.Clear(Q,R))continue;
       Seen.Add(Cell);Points.Add(R);Back.Add(I);
    }
 }
 return false;
}
void FBoarding::Plan(const V2& P,bool Returning)
{
 if(!Open())return;
 const auto& D=Paths[Active];
 Route.Reset();Outward=Returning;Inward=!Returning;
 const FBoardHit H=D.Project(P);
 const int Last=D.Bridge.Num()-1;
 const double First=D.Cross[0],Left=D.Aisles[0];
 const int32 Aim=Returning?0:D.BoardingAisle(GoalRow,GoalSeat);
 if(Aim<0){GoalRow=5;GoalSeat=0;}
 const double GoalX=D.Aisles[FMath::Max(0,Aim)],GoalS=Returning?First:D.Rows[GoalRow].S;
 auto Add=[&](V2 V){if(V2::Distance(Route.Num()?Route.Last():P,V)>.008)Route.Add(V);};
 Add(H.Axis);
 // The arrival lane ends at the forward crossover. Once inside the
 // cabin, changing aisles is possible only at actual open crossovers.
 if(H.Lane>D.Bridge.Num()){
    const auto Point=D.Local(H.Axis);
    const double X=Point.X,S=Point.Y;
    const bool Cross=H.Lane>D.Bridge.Num()+D.Aisles.Num();
    if(Cross)Add(D.At(GoalX,S));
    else if(FMath::Abs(X-GoalX)>.025){
        double Best=1.e9,Link=First;
        for(double C:D.Cross){
           const double Cost=FMath::Abs(C-S)*1.001+FMath::Abs(C-GoalS);
           if(Cost<Best){Best=Cost;Link=C;}
        }
        Add(D.At(X,Link));Add(D.At(GoalX,Link));
    }
    Add(D.At(GoalX,GoalS));
    if(Returning)Add(D.Bridge[Last].P);
 }else if(!Returning){
    for(int32 I=FMath::Max(1,H.Lane);I<=Last;++I)Add(D.Bridge[I].P);
    Add(D.At(Left,First));Add(D.At(GoalX,First));Add(D.At(GoalX,GoalS));
 }else if(H.Lane==D.Bridge.Num())Add(D.Bridge[Last].P);
 if(Returning){
    const int32 N=FMath::Clamp(H.Lane-1,0,Last-1);
    for(int32 I=N;I>=0;--I)Add(D.Bridge[I].P);
 }
}
static const TCHAR* TourGates[]={TEXT("10"),TEXT("C75"),TEXT("H105"),TEXT("G171"),TEXT("D73"),TEXT("H118"),TEXT("C60")};
void FWalk::QuickFlight(AAtlasFly& Fly,bool Manual)
{
 Air.Quick=(Air.Quick+1)%UE_ARRAY_COUNT(TourGates);
 const int32 I=Air.Paths.IndexOfByPredicate([&](const auto& D){return D.Key==TourGates[Air.Quick];});
 if(I<0)return;
 Fly.Go(Spots[Air.Paths[I].Destination].Shot);
 Air.Detect(*this);
 if(!Manual)StartBoarding(Fly,I,true);
}
bool FWalk::StartBoarding(AAtlasFly& Fly,int32 Index,bool Automatic,bool Instant)
{
 if(!Air.Paths.IsValidIndex(Index)||Air.Open()||Riding>=0||Seat>=0||Airborne)return false;
 const auto& D=Air.Paths[Index];
 if(Here!=D.Floor)return false;
 if(!Instant&&!QueueRoute(Floors[Here],Pos,D,Air.Lead)){
    Toast=TEXT("请从登机口前方排队通道进入");ToastAge=2.2f;return false;
 }
 Air.Active=Index;Air.Near=-1;Air.Choose=-1;
 Air.Scan=Instant?2.:0.;Air.Z=D.Bridge[0].Z;Air.Validated=Instant;Air.Pace=Air.Miles=Air.Look=Air.Jump=0.;
 Air.Inward=Automatic;Air.Outward=Air.Seated=Air.Standing=Air.Stepping=false;
 Air.AtRow=Air.Row=Air.Seat=Air.ContinueTo=-1;Air.Rest=0.;Air.Chair=0;Air.Route.Reset();Air.Choices.Reset();
 if(Instant){Pos=D.Bridge[0].P;Air.Lead.Reset();}
 Air.Hit=D.Project(Pos);Air.Show(Index);Air.OpenDoors(Instant?1.:0.);
 Guide.Reset();Drift=V2::ZeroVector;Speed=Stride=0.;Current=D.Destination;
 Nearby=Chair=Picked=-1;ToastAge=0;Invite=0;OnBelt=false;
 StopNotice();UntilPA=60.;Help=false;
 Header=D.Key+TEXT("  登机口");
 Fly.Shot=Spots[Current].Shot;Fly.Place=Header;
 if(Automatic&&Instant)Air.Plan(Pos,false);
 Lights(Fly,.017f,true);
 return true;
}
void FWalk::BoardEnd(AAtlasFly& Fly)
{
 if(!Air.Open())return;
 const auto& P=Air.Paths[Air.Active];
 const int32 Next=Air.ContinueTo;
 Pos=P.Bridge[0].P;Here=P.Floor;Current=P.Destination;Fly.Shot=Spots[Current].Shot;
 Air.Clear();Speed=0.;Drift=V2::ZeroVector;
 Header=Floors[Here].Describe(Pos);Chair=Nearby=-1;Height=FootHeight=1.645;
 Fly.SetActorLocationAndRotation(ToWorld(Pos,Floors[Here].Z+Height),FRotator(Fly.Pitch,Fly.Yaw,0.));
 Toast=TEXT("已回到候机区");ToastAge=1.66f;
 if(Spots.IsValidIndex(Next))GuideTo(Next);
 Lights(Fly,.02f,true);
}
void FWalk::AirSeat(AAtlasFly& Fly,int32 Row,int32 SeatIndex)
{
 if(!Air.Open()||Air.Seated)return;
 const auto& D=Air.Paths[Air.Active];
 if(!D.SeatClear(Row,SeatIndex,D.Local(Pos).X))return;
 Air.GoalRow=Air.Row=Row;Air.GoalSeat=Air.Seat=SeatIndex;Air.Seated=true;Air.Standing=false;Air.Rest=0.;
 Air.Foot=Pos;Air.RestPitch=Fly.Pitch;Air.RestYaw=Fly.Yaw;
 Air.Inward=Air.Outward=false;Air.Jump=0.;Air.Route.Reset();
 Air.Pace=0.;Speed=0.;
}

void FWalk::BoardView(AAtlasFly& Fly,double Dt)
{
 if(!Air.Open())return;
 const auto& D=Air.Paths[Air.Active];
 const int32 Stage=D.Stage(Air.Hit);
 V2 Eye=Pos;
 double Up=1.645;
 if(Air.Seated&&D.Rows.IsValidIndex(Air.Row)){
    const auto& RowRef=D.Rows[Air.Row];
    const double X=RowRef.X[Air.Seat];
    const bool Window=Air.Seat==0||Air.Seat==RowRef.X.Num()-1;
    const V2 SeatedAt=D.At(X*(Window?.974:1.),RowRef.S-.116);
    const double A=EaseAir((Air.Rest-.179)/.673);
    const double AtS=RowRef.S-.191;
    V2 Aisle=D.At(D.Local(Air.Foot).X,AtS);
    Eye=FMath::Lerp(Air.Foot,Aisle,EaseAir(Air.Rest/.225));
    Eye=FMath::Lerp(Eye,D.At(X*(Window?.974:1.),AtS),A);
    Eye=FMath::Lerp(Eye,SeatedAt,EaseAir((Air.Rest-.82)/.18));
    Up-=.165*EaseAir(Air.Rest/.324)+.302*EaseAir((Air.Rest-.674)/.326);
    if(Air.Standing||Air.Rest<1.){
       double Y=D.Heading+(Window?(X<0?-72.:72.):0.);
       Fly.Yaw=TurnAir(Air.RestYaw,Y,EaseAir(Air.Rest));
       Fly.Pitch=FMath::Lerp(Air.RestPitch,Window?-9.1:-5.25,EaseAir(Air.Rest));
    }
    Header=D.Plane+TEXT("    /    ")+RowRef.Seat(Air.Seat);
 }else{
    if(Air.Jump>0.){
       double Amplitude=Stage>=3?.156:Stage==0?.311:.424;
       Up+=Amplitude*FMath::Sin(PI*Air.Jump/.56);
    }
    if(Fly.Prefs.V[AtlasPrefs::Bob]>0&&Air.Pace>.22){
       double Weight=FMath::Min(1.,Air.Pace*.642);
       Up+=.0128*FMath::Sin(Air.Miles*9.45)*Weight;
    }
    const TCHAR* Labels[]={TEXT("登机口"),TEXT("登机连廊"),TEXT("登机廊桥"),TEXT("舱门"),TEXT("客舱")};
    Header=D.Key+TEXT("   /   ")+Labels[FMath::Clamp(Stage,0,4)];
 }
 Fly.SetActorLocationAndRotation(ToWorld(Eye,Air.Z+Up),FRotator(Fly.Pitch,Fly.Yaw,0.));
}
void FWalk::BoardTick(AAtlasFly& Fly,double Dt,V2 Request,double Rate,bool Sprint)
{
 if(!Air.Open())return;
 auto& D=Air.Paths[Air.Active];
 auto Aim=[&](V2 Target,double P,double V){
    if(Air.Look>0.)return;
    if((Target-Pos).SizeSquared()>.0001)
       Fly.Yaw=TurnAir(Fly.Yaw,Direction(Target-Pos),1.-FMath::Exp(-V*Dt));
    Fly.Pitch=FMath::Lerp(Fly.Pitch,P,1.-FMath::Exp(-4.77*Dt));
 };
 auto Step=[&](double Gap){
    Air.Miles+=Gap;
    if(Air.Miles>LastFoot+.723||Air.Miles<LastFoot){
        LastFoot=Air.Miles;++FootNo;
        Sample(Air.Validated?TEXT("step_rubber"):TEXT("step_stone"),.165f);
    }
 };
 Air.Welcome(Pos,Dt);
 Air.Look=FMath::Max(0.,Air.Look-Dt);
 if(Air.Seated){
    Air.Rest=FMath::Clamp(Air.Rest+(Air.Standing?-1.:1.)*Dt*.86,0.,1.);
    BoardView(Fly,Dt);
    if(Air.Standing&&Air.Rest<=0.){
       Air.Seated=Air.Standing=false;Air.AtRow=-1;Pos=Air.Foot;
       if(Air.Auto())Air.Plan(Pos,Air.Outward);
    }
    return;
 }
 if(!Air.Lead.IsEmpty()){
    V2 To=Air.Lead[0]-Pos;
    double Len=To.Size();
    Aim(Air.Lead[0],-5.,6.34);
    double Dist=FMath::Min(Len,Dt*(Sprint?3.671:1.812));
    if(Len>.00001)Pos+=To*(Dist/Len);
    Air.Pace=Dist/Dt;Step(Dist);
    if(Len<=Dist+.001){Pos=Air.Lead[0];Air.Lead.RemoveAt(0);}
    Air.Hit=D.Project(Pos);
    BoardView(Fly,Dt);return;
 }
 if(!Air.Validated){
    if(Air.Scan<.33&&Air.Scan+Dt>=.33)Sample(TEXT("bell"),.27f);
    Air.Scan+=Dt;Air.Pace=0.;
    Air.OpenDoors(EaseAir((Air.Scan-.35)/.806));
    Aim(D.Bridge[1].P,Air.Scan<.54?-12.14:-2.2,8.631);
    if(Air.Scan>=1.221){
        Air.Validated=true;Air.OpenDoors(1.);
        if(Air.Inward)Air.Plan(Pos,false);
    }
    BoardView(Fly,Dt);return;
 }
 if(Air.Jump>0.){Air.Jump+=Dt;if(Air.Jump>=.56)Air.Jump=0.;}
 if(Air.Auto()&&Air.Route.Num()==0){
    if(Air.Outward){BoardEnd(Fly);return;}
    AirSeat(Fly,Air.GoalRow,Air.GoalSeat);
    if(!Air.Seated){Air.Inward=false;Toast=TEXT("请在过道重新选择座位");ToastAge=2.f;}
    BoardView(Fly,Dt);return;
 }
 const auto Before=Pos;
 int Stage=D.Stage(Air.Hit);
 if(Air.Auto()){
    V2 Delta=Air.Route[0]-Pos;
    const double Len=Delta.Size();
    const double Want=Stage>=3?1.191:Stage==0?1.46:1.776;
    const auto Probe=D.Project(Pos+Delta.GetSafeNormal()*FMath::Min(.77,Len));
    const double Grade=(Probe.Z-Air.Z)/FMath::Max(.27,FMath::Min(.77,Len));
    const double Looking=FMath::Clamp(FMath::RadiansToDegrees(FMath::Atan(Grade))*.74-3.83,-29.,18.);
    V2 Target=Air.Route[0];
    if(Len<1.27&&Air.Route.Num()>1){
       Target+=FMath::Min(1.27-Len,V2::Distance(Target,Air.Route[1]))*(Air.Route[1]-Target).GetSafeNormal();
    }
    if(Air.Inward&&Air.WelcomeTime>=0.&&Air.WelcomeTime<2.178){
       const double Turn=EaseAir(Air.WelcomeTime/.542)*(1.-EaseAir((Air.WelcomeTime-1.323)/.855));
       Target=FMath::Lerp(Target,D.Greeter,Turn*.849);
       Aim(Target,Looking-1.8*Turn,6.31);
    }else Aim(Target,Looking,6.79);
    double SpeedGoal=Want*(Sprint?3.6:1.);
    if(!Sprint&&Air.Inward&&Air.WelcomeTime>=0.&&Air.WelcomeTime<2.017){
       const double Slow=EaseAir(Air.WelcomeTime/.396)*(1.-EaseAir((Air.WelcomeTime-1.292)/.725));
       SpeedGoal*=1.-.461*Slow;
    }
    double Angle=Len<.26?0.:FMath::Abs(FMath::FindDeltaAngleDegrees(Fly.Yaw,Direction(Delta)));
    if(Air.Look<=0.&&Angle>47.)SpeedGoal*=FMath::Max(.19,1.-Angle*.0052);
    Air.Pace=FMath::Lerp(Air.Pace,SpeedGoal,1.-FMath::Exp(-Dt*6.17));
    Request=Delta.GetSafeNormal();Rate=FMath::Min(Len/Dt,Air.Pace);
 }else Air.Pace=Rate*Request.Size();
 double Span=Rate*Dt;
 int32 Parts=FMath::Max(1,FMath::CeilToInt(Span/.044));
 for(int32 I=0;I<Parts;++I){
    if(Request.IsNearlyZero())break;
    V2 Q=Pos+Request*(Span/Parts);
    auto Hit=D.Project(Q);
    if(Hit.Lane<0||FMath::Abs(Hit.Z-Air.Z)>.109)break;
    Pos=Hit.Point;Air.Hit=D.Project(Pos);Air.Z=Air.Hit.Z;
 }
 if(Air.Auto()&&Air.Route.Num()&&V2::Distance(Pos,Air.Route[0])<.008){
    Pos=Air.Route[0];Air.Route.RemoveAt(0);
    Air.Hit=D.Project(Pos);Air.Z=Air.Hit.Z;
 }
 const double Moved=(Pos-Before).Size();
 Step(Moved);
 Speed=Moved/Dt;
 if(!Air.Auto()&&Speed<.001)Air.Pace=0.;
 if(D.Stage(Air.Hit)>=4){
    int32 K=D.RowAt(Pos);
    if(K!=Air.AtRow){
       Air.AtRow=K;Air.Chair=0;Air.Choices.Reset();
       if(K>=0){
          const auto& RowRef=D.Rows[K];
          const double X=D.Local(Pos).X;
          for(int32 I:RowRef.Available)if(D.SeatClear(K,I,X))Air.Choices.Add(I);
          if(Air.Choices.IsEmpty())Air.AtRow=-1;
          else if(D.Wide()&&X>0.)Air.Chair=Air.Choices.Num()-1;
       }
    }
 }else Air.AtRow=-1;
 const double Offset=(Pos-D.Bridge[0].P)|(D.Bridge[1].P-D.Bridge[0].P).GetSafeNormal();
 if(Offset>.37||Air.Hit.Lane>1)Air.Stepping=true;
 if(!Air.Auto()&&Air.Hit.Lane==0&&Offset<-.047){BoardEnd(Fly);return;}
 BoardView(Fly,Dt);
}
bool FWalk::OnBoard(AAtlasFly& Fly,APlayerController* PC,float Dt,float Dx,float Dy)
{
 auto Key=[PC](FKey K){return PC->WasInputKeyJustPressed(K);};
 auto Held=[PC](FKey K){return PC->IsInputKeyDown(K);};
 auto Use=Key(EKeys::E)||Key(EKeys::Enter);
 if(!Air.Open()){
    if(!Air.Nearby()||Riding>=0||Airborne||Seat>=0)return false;
    if(Air.HasChoice&&Key(EKeys::Q)){
       for(int32 I=0;I<Air.Paths.Num();++I)if(I!=Air.Near&&Air.Paths[I].Reader==Air.Paths[Air.Near].Reader){
          Air.Near=Air.Choose=I;break;
       }
       return true;
    }
    if(Use||(Key(EKeys::T)&&Guide.Target<0)){
       return StartBoarding(Fly,Air.Near,!Use);
    }
    return false;
 }
 auto& D=Air.Paths[Air.Active];
 if(Key(EKeys::R)){Fly.Go(Spots[D.Destination].Shot);return true;}
 for(int32 I=0;I<10;++I){
    static const FKey Digit[]={EKeys::Zero,EKeys::One,EKeys::Two,EKeys::Three,EKeys::Four,EKeys::Five,EKeys::Six,EKeys::Seven,EKeys::Eight,EKeys::Nine};
    if(Key(Digit[I])){Fly.Go(Quick[I]);return true;}
 }
 float Wish=Held(EKeys::RightMouseButton)?42.f:Fly.Prefs.BaseFov(Air.Seated?77.f:85.f);
 Fly.Optics->SetFieldOfView(FMath::FInterpTo(Fly.Optics->FieldOfView,Wish,Dt,10.87f));
 bool Sprint=Held(EKeys::LeftShift)||Held(EKeys::RightShift);
 int32 F=Held(EKeys::W)-Held(EKeys::S),S=Held(EKeys::D)-Held(EKeys::A);
 if(FMath::Abs(Dx)+FMath::Abs(Dy)>.229f||Held(EKeys::Left)||Held(EKeys::Right))Air.Look=2.3;
 const double Gain=.115*Fly.Optics->FieldOfView/84.;
 Fly.Yaw=FMath::UnwindDegrees(Fly.Yaw+Dx*Gain+(Held(EKeys::Right)-Held(EKeys::Left))*82.f*Dt);
 Fly.Pitch=FMath::Clamp(Fly.Pitch+Dy*Gain+(Held(EKeys::Up)-Held(EKeys::Down))*53.f*Dt,-84.,85.);
 const V2 Forward=DirAir(Fly.Yaw);
 V2 Req=(Forward*double(F)+V2(Forward.Y,-Forward.X)*double(S)).GetSafeNormal();
 if(Key(EKeys::N)&&!Air.Validated){
    Air.Clear();Header=Floors[Here].Describe(Pos);Drift=V2::ZeroVector;return true;
 }
 if(!Air.Seated&&(Key(EKeys::N)||F!=0||S!=0)){
    Air.Inward=Air.Outward=false;Air.Route.Reset();Air.ContinueTo=-1;
 }
 if(Key(EKeys::X)){
    if(!Air.Validated){Air.Clear();return true;}
    if(Air.Seated){Air.Outward=true;Air.Standing=true;}
    else Air.Plan(Pos,true);
 }else if(Key(EKeys::T)&&!Air.Seated){
    if(Air.Auto()){Air.Inward=Air.Outward=false;Air.Route.Reset();Air.ContinueTo=-1;}
    else if(Air.Validated)Air.Plan(Pos,false);
    else Air.Inward=true;
 }else if(Air.Seated){
    if((Use||F||S)&&Air.Rest>.945)Air.Standing=true;
 }else if(Air.AtRow>=0&&Air.Choices.IsValidIndex(Air.Chair)){
    if(Key(EKeys::Q))Air.Chair=(Air.Chair+1)%Air.Choices.Num();
    if(Use)AirSeat(Fly,Air.AtRow,Air.Choices[Air.Chair]);
 }else if(Use&&Air.Validated&&Air.Hit.Lane<2&&Air.Hit.T<.42){Air.Plan(Pos,true);}
 if(Key(EKeys::SpaceBar)&&Air.Validated&&!Air.Seated&&!Air.Auto()&&Air.Jump<=0.)Air.Jump=.0001;
 const double Rate=FMath::Min(Fly.Prefs.GroundSpeed(Sprint,Held(EKeys::LeftControl)),D.Stage(Air.Hit)>=4?2.591:5.672);
 BoardTick(Fly,FMath::Max(.0001f,Dt),Req,Rate,Sprint);
 return true;
}

bool FWalk::LandOnBoard(AAtlasFly& Fly)
{
 const FVector World=Fly.GetActorLocation()*.01;
 V2 Eye(World.Y,World.X);
 // V may have been toggled while looking out of a window. If the player
 // hasn't flown away, return to that exact free seat at seated eye height.
 if(Air.Paths.IsValidIndex(Air.Shown)){
    const int32 ActiveFlight=Air.Shown;
    const auto& D=Air.Paths[ActiveFlight];
    if(FMath::Abs(World.Z-D.Sill-1.178)<.081){
       const int32 Row=D.RowAt(Eye);
       if(Row>=0){
          const auto& R=D.Rows[Row];
          for(int32 SeatIndex:R.Available){
             const int32 Aisle=D.BoardingAisle(Row,SeatIndex);
             if(Aisle<0)continue;
             const bool Window=SeatIndex==0||SeatIndex==R.X.Num()-1;
             const V2 Centre=D.At(R.X[SeatIndex]*(Window?.974:1.),R.S-.116);
             if(V2::Distance(Centre,Eye)>.093)continue;
             const double Yaw=Fly.Yaw,Pitch=Fly.Pitch;
             Enter(Fly,Spots[D.Destination].Shot);
             StartBoarding(Fly,ActiveFlight,false,true);
             Pos=D.At(D.Aisles[Aisle],R.S);
             Air.Hit=D.Project(Pos);Air.Z=D.Sill;Air.Stepping=true;
             Fly.Yaw=D.Heading+180.;Fly.Pitch=-3.;
             AirSeat(Fly,Row,SeatIndex);Air.Rest=1.;
             Fly.Yaw=Yaw;Fly.Pitch=Pitch;BoardView(Fly,.01);
             return true;
          }
       }
    }
 }
 int32 Found=-1;double Score=1.e9;
 for(int32 I=0;I<Air.Paths.Num();++I){
    const FBoardPath& D=Air.Paths[I];
    if(I!=Air.Shown&&V2::Distance(Eye,D.Nose)>75.)continue;
    auto Hit=D.Project(Eye);
    if(I!=Air.Shown&&Hit.Lane<D.Bridge.Num())continue;
    if(Hit.Lane<0||Hit.Error>.011||World.Z-Hit.Z<.068||World.Z-Hit.Z>2.249)continue;
    double W=Hit.Dist+(Air.Shown==I?0.:.61);
    if(W<Score){Found=I;Score=W;}
 }
 if(Found<0)return false;
 const auto& D=Air.Paths[Found];
 double Yaw=Fly.Yaw,Pitch=Fly.Pitch;
 Enter(Fly,Spots[D.Destination].Shot);
 StartBoarding(Fly,Found,false,true);
 Pos=Eye;Air.Hit=D.Project(Pos);Air.Z=Air.Hit.Z;
 Fly.Yaw=Yaw;Fly.Pitch=Pitch;Air.Stepping=true;BoardView(Fly,.01);
 return true;
}
FString FBoarding::Instruction()const
{
 if(!Open()){
    if(!Nearby())return FString();
    return HasChoice?TEXT("Q 切换航班    E 检票    T 自动登机"):TEXT("E   检票进入廊桥       T   自动登机至 6A");
 }
 const auto& D=Paths[Active];
 if(!Lead.IsEmpty())return TEXT("前往自助闸机    /    N 取消");
 if(!Validated)return Scan<.33?TEXT("正在读取登机牌"):TEXT("核验通过     欢迎登机");
 if(Seated)return Standing?TEXT("正在起身"):TEXT("E   起身       C   选座       鼠标   环顾       X   返回候机区");
 if(Auto())return Outward?FString(TEXT("返回候机区    /    Shift 加速    WASD 接管")):TEXT("前往 ")+GoalCode()+TEXT("    /    C 选座    Shift 加速    WASD 接管");
 if(AtRow>=0&&D.Rows.IsValidIndex(AtRow)){
    const auto& R=D.Rows[AtRow];
    if(Choices.IsValidIndex(Chair))return TEXT("E   入座 ")+R.Seat(Choices[Chair])+(Choices.Num()>1?TEXT("      Q   换座"):TEXT(""))+TEXT("      C   选座      T   前往 ")+GoalCode()+TEXT("      X   返程");
 }
 return TEXT("WASD   行走      C   选座      T   前往 ")+GoalCode()+TEXT("      X   返回候机区");
}
void FWalk::BoardShot(AAtlasFly& Fly,int32 Id)
{
 const int32 V=(Id-5000)%20,Demo=(Id-5000)/20;
 const auto K=Air.Paths.IndexOfByPredicate([&](const FBoardPath& D){return D.Key==TourGates[Demo%UE_ARRAY_COUNT(TourGates)];});
 if(K<0)return;
 const auto& D=Air.Paths[K];
 Enter(Fly,Spots[D.Destination].Shot);
 Air.Detect(*this);
 if(V!=0)StartBoarding(Fly,K,false,true);
 const int End=D.Bridge.Num()-1;
 const double S=D.Cross[0],X=D.Aisles[0];
 auto Set=[&](V2 At,double H,V2 Aim,double Z,double Fov){
    Pos=At;Air.Hit=D.Project(Pos);Air.Z=Air.Hit.Z;
    FRotator R=(ToWorld(Aim,Z)-ToWorld(At,H)).Rotation();
    Fly.Pitch=R.Pitch;Fly.Yaw=R.Yaw;
    Fly.SetActorLocationAndRotation(ToWorld(At,H),R);
    Fly.Optics->SetFieldOfView(Fov);Fly.Lens=Fov;
    if(Air.Open())BoardView(Fly,.01);
    Fly.SetActorLocationAndRotation(ToWorld(At,H),R);
 };
 auto Along=[&](int A,double T,int B,double Fov){
    const auto& F=D.Bridge[A];const auto& To=D.Bridge[A+1];
    Set(FMath::Lerp(F.P,To.P,T),FMath::Lerp(F.Z,To.Z,T)+1.609,D.Bridge[B].P,D.Bridge[B].Z+1.343,Fov);
 };
 if(V==1)Along(0,.021,2,81.);
 if(V==2)Along(1,.59,4,82.);
 if(V==3)Along(3,.042,FMath::Min(6,End),82.);
 if(V==4)Along(End-4,.48,End-3,83.);
 if(V==5)Along(End-3,.33,End-1,79.);
 if(V==6)Along(End-2,.707,End,81.);
 if(V==7)Set(D.Bridge.Last().P,D.Sill+1.585,D.At(.23,S+.417),D.Sill+1.341,82.);
 if(V==8)Set(D.At(X,S+.02),D.Sill+1.547,D.At(X,S+8.56),D.Sill+1.112,84.);
 if(V==9)Set(D.At(X,D.Rows[3].S),D.Sill+1.576,D.At(X,D.Rows[12].S),D.Sill+1.03,86.);
 if(V==10)Set(D.At(X,D.Rows[10].S),D.Sill+1.56,D.At(X,D.Rows[1].S),D.Sill+1.087,80.);
 if(V==11||V==12){
    Pos=D.At(X,D.Rows[5].S);Air.Hit=D.Project(Pos);Air.Z=D.Sill;AirSeat(Fly,5,0);Air.Rest=1.;
    Fly.Yaw=D.Heading-(V==11?87.:16.);Fly.Pitch=V==11?-14.:-4.;BoardView(Fly,.033);
    Fly.Optics->SetFieldOfView(V==11?79.f:86.f);
 }
 if(V==13)Set(D.At(X,D.Cross.Last()-.42),D.Sill+1.547,D.At(X,S+5.),D.Sill+.75,83.);
 if(V==14){
    double U=D.Wide()?.017:.942;
    Set(D.At(U-1.022,S-.006),D.Sill+1.54,D.At(U,S+.714),D.Sill+1.394,45.);
 }
 if(V==15)Set(D.At(X,D.Rows[5].S),D.Sill+1.342,D.At(D.Rows[5].X[0],D.Rows[5].S),D.Sill+.874,81.);
 if(V==16)Set(D.At(X,D.Rows[7].S-.154),D.Sill+1.332,D.At(.00,D.Rows[10].S),D.Sill+1.207,67.);
 if(V==17)Set(D.At(X,S+.09),D.Sill+1.527,D.Bridge[End-1].P,D.Sill+1.273,86.);
 if(V==18)Set(D.At(D.Aisles.Last(),D.Rows[6].S),D.Sill+1.541,D.At(D.Aisles.Last(),D.Rows[14].S),D.Sill+1.134,75.);
 if(V==19)Set(D.At(X,D.Rows[0].S-1.017),D.Sill+1.318,D.At(X-.87,D.Rows[0].S),D.Sill+1.102,76.);
 Fly.Shot=Id;Lights(Fly,.1f,true);
}
}
