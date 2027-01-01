#pragma once
#include "CoreMinimal.h"
#include "GroundMesh.h"
#include "WalkMetro.h"
#include "WalkBoarding.h"

class AAtlasFly;
class UPointLightComponent;
class UInstancedStaticMeshComponent;
class UAudioComponent;
class USoundWaveProcedural;
class APlayerController;

namespace Passenger
{
using V2=FVector2D;
struct FEdge
{
 V2 A,B;
};
struct FZone
{
 FString Name;
 FBox2D Area;
};
struct FSeat
{
 V2 Approach,Eye;
 double Height;
};
struct FFloor
{
 FString Id,Title,City;
 double Z=0.;
 FBox2D Bounds;
 TArray<FEdge> Edges,Contour;
 TMap<int32,TArray<int32>> Scan;
 TMap<int32,TArray<int32>> Surface;
 TArray<FZone> Zones;
 TArray<int32> Doors,Emitters,Tracks;
 TArray<FSeat> Chairs;
 TMap<FIntPoint,TArray<int32>> Rows;
 static FIntPoint SeatCell(V2 P){return {int32(FMath::FloorToInt(P.X*.5)),int32(FMath::FloorToInt(P.Y*.5))};}
 bool Contains(const V2& P) const;
 bool Advance(V2& P,V2 Delta) const;
 bool Clear(const V2& P,const V2& Q) const;
 FString Describe(const V2& P) const;
};
struct FPortal
{
 int32 From=0,To=0;
 int8 Flow=0;
 bool DepartureLink=false;
 FString Name,Kind,Extra;
 V2 P,Q;
 double Yaw=0,Exit=0,Duration=0,Radius=0,Lead=0,Run=0,Bay=0;
};
struct FDestination
{
 FString Key,Name,Kind;
 V2 Pos;
 int32 Shot=0,Floor=0;
 double Yaw=0,Pitch=0,Fov=0,Eye=1.645;
};
struct FFixture
{
 FVector Pos;
 FLinearColor Color;
 double Radius=0,Power=0;
};
struct FLightSlot
{
 TWeakObjectPtr<UPointLightComponent> Lamp;
 int32 Ref=INDEX_NONE;
 float Gain=0.f;
};
struct FTravelator
{
 V2 A,B;
 double Width=0,Speed=0;
};
struct FPassenger
{
 int32 Floor=0,Index=0;
 FString Key,Kind;
 V2 A,B;
 double Phase=0,Speed=0,Alt=0;
 FVector Scale=FVector::OneVector;
 TWeakObjectPtr<UInstancedStaticMeshComponent> Mesh;
 TArray<V2> Path;
 TArray<double> Lengths;
};
struct FSound
{
 TArray<int16> PCM;
 int32 Channels=1;
 double Cursor=0.,Rate=1.;
 float Fade=0,Volume=0,Gain=0;
 bool Loop=false,Running=false;
};
struct FTriangle
{
 int32 XY[6],Next[3];
 V2 At(int32 K) const {return V2(XY[2*K]*.001,XY[2*K+1]*.001);}
 V2 Center() const {return (At(0)+At(1)+At(2))/3.;}
};
struct FRouteTask
{
 int32 Index=-1;
 double Value=0.;
 bool operator<(const FRouteTask& Other)const{return Value<Other.Value;}
};
struct FGuide
{
 TArray<FTriangle> Cells;
 TArray<int32> Dest,From,To,Tip;
 TMultiMap<int32,int32> Links;
 TArray<double> Cost;
 TArray<FRouteTask> Open;
 TArray<V2> Line;
 V2 Last=V2::ZeroVector;
 int32 Target=-1,Leg=-1,Level=-1,ConnectFlight=-1;
 int8 SatelliteFlow=0,ArrivalStation=0,ArrivalFlow=0;
 double Distance=0.,LastUpdate=-100.;
 bool Ready=false,Pending=false;
 bool Following=false;
 double Pace=0.,LookTime=0.,AtEnd=0.;
 void StopFollow();
 void Reset();
};
struct FWalk
{
 FGuide Guide;
 FShuttle Shuttle;
 FBoarding Air;
 void QuickFlight(AAtlasFly& Fly,bool Manual);
 bool StartBoarding(AAtlasFly& Fly,int32 Index,bool Automatic,bool Instant=false);
 bool OnBoard(AAtlasFly& Fly,APlayerController* PC,float Dt,float Dx,float Dy);
 void BoardTick(AAtlasFly& Fly,double Dt,V2 Request,double Rate,bool Sprint);
 void BoardView(AAtlasFly& Fly,double Dt);
 void BoardEnd(AAtlasFly& Fly);
 bool LandOnBoard(AAtlasFly& Fly);
 void AirSeat(AAtlasFly& Fly,int32 Row,int32 Seat);
 void SeatMenu(AAtlasFly& Fly,APlayerController* PC,V2 Local,bool Mouse);
 void BoardShot(AAtlasFly& Fly,int32 Id);
 void PeopleShot(AAtlasFly& Fly,int32 Id);
 void ShuttleJourney(AAtlasFly& Fly,bool East,bool International,bool AtStairs,bool Through=false);
 TArray<FFloor> Floors;
 TArray<FPortal> Doors;
 TArray<FDestination> Spots;
 TArray<FTravelator> Tracks;
 TArray<FFixture> Lamps;
 TArray<FLightSlot> Pool;
 TArray<FPassenger> Motion;
 TMap<FString,FSound> Sounds;
 TWeakObjectPtr<UAudioComponent> Mixer;
 TWeakObjectPtr<USoundWaveProcedural> Wave;
 TArray<float> Bus;
 TArray<int16> MixBuffer;
 int32 Queues=0,Peaks=0;
 void Mix();
 TMap<int32,int32> ShotIndex;
 TArray<int32> MenuItems,PhotoViews;
 TArray<FString> Sections;
 int32 Here=INDEX_NONE;
 int32 FlyFloor=INDEX_NONE,ReturnFloor=INDEX_NONE;
 // Here is a valid floor only for the indoor passenger controller.
 bool Indoors()const{return Active&&Here>=0;}
 bool Outside()const{return Active&&Here==INDEX_NONE;}
 FGroundMesh GroundMesh;
 FGroundBody Body;
 void StartOutside(AAtlasFly& Fly,double Z);
 void GroundStep(AAtlasFly& Fly,V2 Request,float Dt,bool Sprint);
 void GroundTick(AAtlasFly& Fly,V2 Delta,double Dt);
 void GroundContact(AAtlasFly& Fly,FSupport Support,bool Touchdown);
 bool ReachFloor(AAtlasFly& Fly);
 bool ExitAtDoor(AAtlasFly& Fly,V2 Delta);
 void ResetOutside(AAtlasFly& Fly);
 void GroundView(AAtlasFly& Fly,double Gain=0.,bool Sprint=false);
 V2 ReturnPos=V2::ZeroVector;
 int32 FindLevel(FVector Eye,bool Walkable)const;
 void Land(AAtlasFly& Fly);
 void Jump();
 bool Airborne=false;
 double JumpTime=0.,JumpHeight=0.;
 V2 LaunchBelt=V2::ZeroVector;
 int32 Current=INDEX_NONE,Nearby=INDEX_NONE,Riding=INDEX_NONE;
 int32 Seat=INDEX_NONE,Chair=INDEX_NONE;
 double Rest=0.,SeatYaw=0.,SeatPitch=0.;
 bool Standing=false;
 bool Menu=false,Map=false,Muted=false,HasAudio=false,Help=false,Active=false;
 int32 Group=0,Item=0,Hover=-1;
 int32 FacilityFilter=0;
 TArray<FString> FacilityLabels;
 V2 Pos=V2::ZeroVector,Drift=V2::ZeroVector,Start=V2::ZeroVector;
 V2 Cursor=V2::ZeroVector,MapFocus=V2::ZeroVector;
 double Zoom=1.,Speed=0.,Travel=0.,Height=1.645,Stride=0.,Raised=0.,LastFoot=0.,Fade=0.;
 double Time=0.,Elapsed=0.,Invite=10.,LastSound=0.,LastLamp=-1.;
 FString Header,Toast;
 float ToastAge=0;
 double RideYaw=0.,RidePitch=0.,TurnOffset=0.,GlidePitch=0.,FootHeight=1.645;
 V2 BeginRide=V2::ZeroVector;
 bool OnBelt=false,StepStone=true,QuietPA=false,InTrain=false;
 double UntilPA=11.8;
 int32 Announced=0;
 FString PreviousPA;
 void StopNotice();
 int32 LastFloor=INDEX_NONE,FootNo=0,Picked=INDEX_NONE;
 int32 Quick[10]={};
 TArray<TArray<int32>> Pages;
 TArray<FString> MenuTags;
 bool Finding=false;
 FString Query;
 TArray<FString> Terms;
 void BuildTerms();
 void Search();
 void UseQuery(const FString& Entered);
 bool Read(AAtlasFly& Fly);
 bool Enclosed(const FVector& World) const;
 bool OutsideStep(const FVector& Last,FVector& Goal) const;
 void PrepareDirectory();
 void SetPage(int32 Page);
 bool ReadRoutes(const FString& Doc);
 int32 Locate(int32 Floor,V2 P) const;
 void GuideTo(int32 Index,bool Immediate=false);
 void GuideStep(bool Immediate=false);
 void FollowStep(AAtlasFly& Fly,float Dt,float Dx,float Dy,bool Sprint,bool Slow);
 V2 Conveyor() const;
 bool Route(int32 Floor,V2 Point,TArray<V2>& Path,int32& Link) const;
 bool ValidateRoutes();
 int32 CheckReclaim(int32 Target,int32& Wrong,bool LogPaths=false) const;
 bool ValidateDeparture(int32 Dest,bool LogPaths=false,const FDestination* StartAt=nullptr) const;
 void Panel(AAtlasFly& Fly,APlayerController* PC,int32 Mode);
 bool Input(AAtlasFly& Fly,APlayerController* PC,float Dt);
 void MenuInput(AAtlasFly& Fly,APlayerController* PC,float Dt);
 void NearbyPortal(AAtlasFly& Fly);
 void TravelStep(AAtlasFly& Fly,float Dt,float MouseX=0,float MouseY=0);
 void Board(AAtlasFly& Fly,int32 Ref);
 void CheckSeat(AAtlasFly& Fly);
 bool Sit(AAtlasFly& Fly,APlayerController* PC,float Dt,float Dx,float Dy);
 void Footstep(AAtlasFly& Fly,FVector2D Request,float Dt,bool Sprint);
 void Passengers(AAtlasFly& Fly,float Dt,bool Force);
 void PlaySounds(AAtlasFly& Fly,float Dt);
 void Sample(FString Name,float Factor=1.f);
 void LoadSounds(AAtlasFly& Fly);
 bool Enter(AAtlasFly& Fly,int32 Shot);
 void UpdateScene(AAtlasFly& Fly,float Dt,bool Reset=false);
 void Lights(AAtlasFly& Fly,float Dt,bool Reset);
 void RenderFilm(AAtlasFly& Fly,double U);
 void Leave(AAtlasFly& Fly);
};
}

