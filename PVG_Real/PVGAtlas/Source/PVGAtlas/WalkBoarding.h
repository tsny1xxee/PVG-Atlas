#pragma once
#include "CoreMinimal.h"
class AActor;
class AAtlasFly;
class UMaterialInstanceDynamic;
class UInstancedStaticMeshComponent;
namespace Passenger
{
struct FWalk;
struct FBoardNode
{
 FVector2D P;
 double Z=0.,Width=0.;
 int32 Stage=0;
};
struct FBoardLane
{
 FBoardNode A,B;
};
struct FBoardHit
{
 int32 Lane=-1;
 FVector2D Axis=FVector2D::ZeroVector,Point=FVector2D::ZeroVector;
 double Z=0.,Error=1.e8,T=0.,Dist=0.;
};
struct FCabinRow
{
 int32 Number=0;
 double S=0.;
 TArray<double> X;
 FString Letters;
 TArray<int32> Available;
 FString Seat(int32 I)const{return FString::FromInt(Number)+Letters.Mid(I,1);}
};
struct FBoardPath
{
 FString Key,Ref,Flight,Plane,IATA,City,Clock,Group,Terminal;
 int32 Floor=-1,Destination=-1,Reader=-1;
 TArray<FBoardNode> Bridge;
 TArray<FBoardLane> Lanes;
 TArray<FCabinRow> Rows;
 TArray<int32> Emitters;
 TArray<double> Cross,Aisles;
 TArray<TWeakObjectPtr<AActor>> Shell;
 FVector2D Nose,Right,Back,Greeter;
 double Sill=0.,Heading=0.,Radius=0.;
 bool Wide()const{return Aisles.Num()==2;}
 FVector2D At(double X,double S)const{return Nose+Right*X+Back*S;}
 FVector2D Local(FVector2D P)const{return {(P-Nose)|Right,(P-Nose)|Back};}
 FBoardHit Project(FVector2D P)const;
 int32 Stage(const FBoardHit& Hit)const;
 int32 RowAt(FVector2D P)const;
 bool SeatClear(int32 Row,int32 Seat,double FromX)const;
 int32 BoardingAisle(int32 Row,int32 Seat)const;
 FVector2D SeatSlot(int32 Row,int32 Seat,int32 First)const;
};
struct FBoardGuest
{
 TWeakObjectPtr<UInstancedStaticMeshComponent> Mesh;
 int32 Instance=-1,Row=-1,Chair=-1;
 double Progress=0.,Settle=0.,Phase=0.;
};
struct FBoarding
{
 FBoardGuest Guests[2];
 TArray<double> Distances;
 double GuestTime=0.;
 void StartGuests();
 void ClearGuests();
 void StepGuests(FVector2D Position,double Dt,bool Force=false);
 void PrepareGuests(FWalk& Walk);
 TArray<FBoardPath> Paths;
 TArray<TWeakObjectPtr<UMaterialInstanceDynamic>> Covers;
 TWeakObjectPtr<UMaterialInstanceDynamic> Reader,People;
 double WelcomeTime=-1.,Turn=0.,Bend=0.;
 void Welcome(FVector2D Eye,double Dt);
 TArray<FVector2D> Lead;
 TArray<FVector2D> Route;
 TArray<int32> Choices;
 int32 ContinueTo=-1;
 int32 GoalRow=5,GoalSeat=0,MarkRow=5,MarkSeat=0,TopRow=0,Hot=-1;
 static constexpr int32 PageRows=11;
 bool SeatChart=false;
 FString GoalCode()const;
 void MarkGoal();
 int32 Active=-1,Shown=-1,Near=-1,Quick=-1,Choose=-1,AtRow=-1,Chair=0;
 int32 Row=-1,Seat=-1;
 double Z=0.,Scan=0.,Slide=0.,Rest=0.,RestYaw=0.,RestPitch=0.,Pace=0.,Look=0.,Jump=0.,Miles=0.;
 bool Inward=false,Outward=false,Seated=false,Standing=false,Validated=false,HasChoice=false,Stepping=false;
 FBoardHit Hit;
 FVector2D Foot=FVector2D::ZeroVector;
 bool Open()const{return Paths.IsValidIndex(Active);}
 bool Auto()const{return Inward||Outward;}
 bool Nearby()const{return Paths.IsValidIndex(Near);}
 void Clear();
 void Show(int32 Index);
 void OpenDoors(double Amount);
 void Load(AAtlasFly& Fly,FWalk& Walk);
 void Detect(FWalk& Walk);
 void Plan(const FVector2D& P,bool Returning);
 FString Instruction()const;
};
}
