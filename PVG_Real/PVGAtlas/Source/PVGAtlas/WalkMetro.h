#pragma once
#include "CoreMinimal.h"

class UStaticMeshComponent;
class UPointLightComponent;
class AAtlasFly;

namespace Passenger
{
struct FWalk;
struct FPortal;

struct FShuttlePart
{
 TWeakObjectPtr<UStaticMeshComponent> Mesh;
 FVector Base=FVector::ZeroVector;
 FQuat Orientation=FQuat::Identity;
 int32 Station=INDEX_NONE;
 int8 Side=0,Slide=0;
 bool Platform=false;
};

struct FMovingFlight
{
 TWeakObjectPtr<UStaticMeshComponent> Mesh;
 FVector Base=FVector::ZeroVector,Pitch=FVector::ZeroVector;
 double Frequency=0.;
 int32 Door=INDEX_NONE;
};

struct FShuttle
{
 TArray<FShuttlePart> Cars;
 TArray<FMovingFlight> Flights;
 TArray<TWeakObjectPtr<UPointLightComponent>> Ceiling;
 int32 From=INDEX_NONE,To=INDEX_NONE,Side=0;
 double Progress=0.,Closed=0.,Motor=0.,Seconds=0.;
 bool FreeLook=false,Fast=false;
 FVector Translation=FVector::ZeroVector;
 void Attach(AAtlasFly& Fly,const FWalk& Walk);
 void StepFlights(const FVector& Eye,double Dt,int32 Active);
 void Animate(AAtlasFly& Fly,const FWalk& Walk,const FPortal& D,double Time);
 void Reset();
};

}
