#pragma once
#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "PVGImport.generated.h"

class UStaticMesh;
class UMaterialInterface;

UCLASS()
class PVGBUILDER_API UPVGImport : public UBlueprintFunctionLibrary
{
 GENERATED_BODY()
 public:
 UFUNCTION(BlueprintCallable, Category="PVG")
 static UStaticMesh* ReadModel(const FString& Filename,const FString& PackageName, UMaterialInterface* Surface);
 UFUNCTION(BlueprintCallable, Category="PVG")
 static AActor* Scatter(UObject* Context, UStaticMesh* Mesh, const FString& Name, const TArray<FTransform>& Placements, int32 MaxDistance, bool Shadows);
 UFUNCTION(BlueprintCallable, Category="PVG")
 static int32 FaceCount(UStaticMesh* Mesh);
 UFUNCTION(BlueprintCallable, Category="PVG")
 static int32 RenderLodCount(UStaticMesh* Mesh);
 UFUNCTION(BlueprintCallable, Category="PVG")
 static TArray<FVector> CornerPositions(UStaticMesh* Mesh);
 UFUNCTION(BlueprintCallable, Category="PVG")
 static FVector PerspectiveView(UObject* WorldContext, bool Write, FVector Position, FRotator Look);
};
