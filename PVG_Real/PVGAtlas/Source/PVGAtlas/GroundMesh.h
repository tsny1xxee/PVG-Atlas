#pragma once
#include "CoreMinimal.h"

// The camera pawn has no engine body. These contacts are in the same east,
// north, up metre frame as PVGM and the passenger floor masks.
namespace Passenger
{
enum class EGround : uint32 {
 None, Grass, Soil, Water, R17R, R17L, R16R, R16L, R15, Taxi, Apron, Road, Bridge,
 T1, T2, S1, S2, T3, Building, Gate, Plane, Vehicle, Fixture, Tree, Transit, Deck, Count
};

struct FSupport
{
 double Z=-1.e10;
 EGround Kind=EGround::None;
 bool Valid()const{return Kind!=EGround::None;}
};

struct FGroundFace
{
 FVector A,B,C;
 EGround Kind;
 // A two-sided vertical sweep and a circle against a height-clipped face.
 bool Sample(FVector2D P,double Edge,double& Z,bool Foot)const;
 bool Slide(FVector2D From,FVector2D& To,double Low,double High,double Radius)const;
};

struct FGroundMesh
{
 static constexpr double EyeHeight=1.645,Head=1.79,Radius=.292,Step=.34;
 bool Load();
 bool Ready()const{return !Bytes.IsEmpty();}
 // Keep only contacts around the character. Static and instanced models
 // use the same hierarchy, independently of draw distance or rendering LOD.
 void Gather(FVector2D P,double Reach,double Low,double High,TArray<FGroundFace>& Out)const;
 static FSupport Below(const TArray<FGroundFace>& Faces,FVector2D P,double Limit,double Rim=.028);
 static double Ceiling(const TArray<FGroundFace>& Faces,FVector2D P,double Above);
 static FVector2D Move(const TArray<FGroundFace>& Faces,FVector2D P,FVector2D Delta,double Z,bool InAir);
 static const TCHAR* Label(EGround Kind,double Z);
private:
 TArray<uint8> Bytes;
};

struct FGroundBody
{
 double Z=0.,Velocity=0.,LaunchZ=0.,ViewOffset=0.;
 double HomeZ=0.,HomeYaw=0.,HomePitch=0.;
 bool SetHome=false,FastDrop=false,Jumping=false;
 EGround Kind=EGround::None;
 TArray<FGroundFace> Faces;
};
}
