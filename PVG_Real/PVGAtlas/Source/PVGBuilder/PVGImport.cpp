#include "PVGImport.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshSourceData.h"
#include "Engine/World.h"
#include "Editor/UnrealEdTypes.h"
#include "Engine/Engine.h"
#include "RawMesh.h"
#include "AssetRegistry/AssetRegistryModule.h"
#include "AssetCompilingManager.h"
#include "Materials/MaterialInterface.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "GameFramework/Actor.h"
#include "Misc/FileHelper.h"
#include "Misc/PackageName.h"
#include "StaticMeshResources.h"
#include "UObject/Package.h"

DEFINE_LOG_CATEGORY_STATIC(LogAtlasImport,Log,All)

struct FPVCorner {
 float X,Y,Z,NX,NY,NZ,U,V,R,G,B,Roughness,Metal,Glow;
};
static_assert(sizeof(FPVCorner)==56);

UStaticMesh* UPVGImport::ReadModel(const FString& Filename,const FString& PackageName,UMaterialInterface* Surface) {
 TArray<uint8> Bytes;
 if(!Surface || !FPackageName::IsValidLongPackageName(PackageName) || !FFileHelper::LoadFileToArray(Bytes,*Filename) || Bytes.Num()<12 || FMemory::Memcmp(Bytes.GetData(),"PVGM",4)!=0) return nullptr;
 uint32 N=0,T=0;
 FMemory::Memcpy(&N,Bytes.GetData()+4,4);
 FMemory::Memcpy(&T,Bytes.GetData()+8,4);
 if(N<3 || !T || int64(Bytes.Num())!=12+int64(N)*56+int64(T)*12) return nullptr;
 const FPVCorner* V=reinterpret_cast<const FPVCorner*>(Bytes.GetData()+12);
 const uint32* Ids=reinterpret_cast<const uint32*>(V+N);
 FRawMesh Raw;
 Raw.VertexPositions.Reserve(N);
 for(uint32 i=0;i<N;++i) {
    const FPVCorner& P=V[i];
    const FVector3f Pos(P.Y*100,P.X*100,P.Z*100);
    if(Pos.ContainsNaN())return nullptr;
    Raw.VertexPositions.Add(Pos);
 }
 Raw.WedgeIndices.Append(Ids,T*3);
 Raw.FaceSmoothingMasks.Init(0,T);
 Raw.FaceMaterialIndices.Init(0,T);
 for (int32 k=0;k<4;k++) Raw.WedgeTexCoords[k].Reserve(T*3);
 Raw.WedgeTangentX.Reserve(T*3);
 Raw.WedgeTangentY.Reserve(T*3);
 Raw.WedgeTangentZ.Reserve(T*3);
 for (uint32 j=0;j<T*3;j++){
    const uint32 I=Ids[j];
    if(I>=N)return nullptr;
    const FPVCorner& P=V[I];
    FVector3f Z(P.NY,P.NX,P.NZ);
    Z=Z.GetSafeNormal();
    if(Z.IsNearlyZero())Z=FVector3f(0,0,1);
    FVector3f X=(FMath::Abs(Z.Z)<0.98f ? FVector3f(0,0,1) : FVector3f(0,1,0)) ^ Z;
    X.Normalize();
    const FVector3f Y=Z ^ X;
    Raw.WedgeTangentX.Add(X); Raw.WedgeTangentY.Add(Y); Raw.WedgeTangentZ.Add(Z);
    Raw.WedgeTexCoords[0].Emplace(P.U,P.V);
    Raw.WedgeTexCoords[1].Emplace(P.R,P.G);
    Raw.WedgeTexCoords[2].Emplace(P.B,P.Roughness);
    Raw.WedgeTexCoords[3].Emplace(P.Metal,P.Glow);
 }
 if(!Raw.IsValid()){UE_LOG(LogAtlasImport,Error,TEXT("Invalid model %s"),*Filename);return nullptr;}
 UPackage* Pkg=CreatePackage(*PackageName);
 Pkg->FullyLoad();
 const FName AssetName(*FPackageName::GetLongPackageAssetName(PackageName));
 UStaticMesh* Mesh=FindObject<UStaticMesh>(Pkg,*AssetName.ToString());
 const bool bNew=Mesh==nullptr;
 if(bNew)Mesh=NewObject<UStaticMesh>(Pkg,AssetName,RF_Public|RF_Standalone);
 else Mesh->PreEditChange(nullptr);
 Mesh->SetLightingGuid();
 Mesh->GetStaticMaterials().Reset();
 Mesh->GetStaticMaterials().Add(FStaticMaterial(Surface,TEXT("Atlas"),TEXT("Atlas")));
 const bool Plane=PackageName.Contains(TEXT("/Fleet/AC_")) || PackageName.Contains(TEXT("/Onboard/Air_"));
 const FString SurfaceKind=Surface->GetName();
 const bool Crowd=SurfaceKind.EndsWith(TEXT("WalkPeople"))||SurfaceKind.EndsWith(TEXT("WalkPace"));
 const bool AirSeats=SurfaceKind.EndsWith(TEXT("WalkSeatAir"));
 const bool Ground=PackageName.Contains(TEXT("/Fleet/GSE_")) || PackageName.Contains(TEXT("/Fleet/NPC_"));
 const bool RoadCar=PackageName.Contains(TEXT("/Traffic/V")) || PackageName.Contains(TEXT("/Transit/DeckCar"));
 const bool Tree=PackageName.Contains(TEXT("/Trees/Grove"));
 const int32 Depth=(Plane || Ground || Crowd)?4:(RoadCar || Tree || AirSeats)?3:1;
 Mesh->SetNumSourceModels(Depth);
 Mesh->SetAutoComputeLODScreenSize(Depth<=1);
 FStaticMeshSourceModel& Source=Mesh->GetSourceModel(0);
 Source.BuildSettings.bRecomputeNormals=false;
 Source.BuildSettings.bRecomputeTangents=false;
 Source.BuildSettings.bUseMikkTSpace=false;
 Source.BuildSettings.bGenerateLightmapUVs=false;
 Source.BuildSettings.bUseFullPrecisionUVs=true;
 Source.BuildSettings.bRemoveDegenerates=true;
 Source.BuildSettings.bBuildReversedIndexBuffer=false;
 Source.BuildSettings.bUseHighPrecisionTangentBasis=false;
 Source.ScreenSize.Default=1.f;
 Source.SaveRawMesh(Raw);
 for (int32 Level=1;Level<Depth;Level++){
    FStaticMeshSourceModel& Lod=Mesh->GetSourceModel(Level);
    Lod.BuildSettings=Source.BuildSettings;
    Lod.ReductionSettings.BaseLODModel=0;
    float Percent[]={1.f,Plane?.253f:Ground?.185f:.325f,Plane?.074f:Ground?.042f:.089f,Plane?.026f:.015f};
    float Diameter[]={1.f,Plane?.385f:.224f,Plane?.158f:.086f,Plane?.066f:.039f};
    // Preserve the face and animated hands up close. Individual instances in distant
    // queues and seating banks only need an articulated silhouette.
    if(Crowd){
       Percent[1]=.248f;Percent[2]=.062f;Percent[3]=.019f;
       Diameter[1]=.225f;Diameter[2]=.107f;Diameter[3]=.052f;
    }else if(AirSeats){
       Diameter[1]=.195f;Diameter[2]=.073f;
    }
    Lod.ReductionSettings.PercentTriangles=Percent[Level];
    Lod.ReductionSettings.MaxDeviation=0.0f;
    Lod.ReductionSettings.bRecalculateNormals=false;
    Lod.ScreenSize.Default=Diameter[Level];
 }
 Mesh->SetLightMapCoordinateIndex(0);
 Mesh->CreateBodySetup();
 Mesh->Build(true);
 FAssetCompilingManager::Get().FinishAllCompilation();
 if(bNew) FAssetRegistryModule::AssetCreated(Mesh);
 Mesh->MarkPackageDirty();
 UE_LOG(LogAtlasImport,Display,TEXT("Imported %s / %u faces to %d"),*AssetName.ToString(),T,FaceCount(Mesh));
 return Mesh;
}

int32 UPVGImport::FaceCount(UStaticMesh* Mesh){
 if(!Mesh || !Mesh->GetRenderData() || Mesh->GetRenderData()->LODResources.Num()==0)return -1;
 return Mesh->GetRenderData()->LODResources[0].GetNumTriangles();
}

int32 UPVGImport::RenderLodCount(UStaticMesh* Mesh){
 return Mesh && Mesh->GetRenderData()?Mesh->GetRenderData()->LODResources.Num():-1;
}

TArray<FVector> UPVGImport::CornerPositions(UStaticMesh* Mesh){
 TArray<FVector> Out;
 if(FaceCount(Mesh)<=0 || FaceCount(Mesh)>100) return Out;
 const auto& V=Mesh->GetRenderData()->LODResources[0].VertexBuffers.PositionVertexBuffer;
 for(uint32 i=0;i<V.GetNumVertices();++i)Out.Add(FVector(V.VertexPosition(i)));
 return Out;
}

FVector UPVGImport::PerspectiveView(UObject* WorldContext,bool Write,FVector Position,FRotator Look){
 UWorld* World=GEngine->GetWorldFromContextObject(WorldContext,EGetWorldErrorMode::ReturnNull);
 if(!World)return FVector::ZeroVector;
 if(Write){
    if(World->EditorViews.Num()<int32(LVT_MAX))World->EditorViews.SetNum(LVT_MAX);
    auto& View=World->EditorViews[LVT_Perspective];
    View.CamPosition=Position;
    View.CamRotation=Look;
    View.CamUpdated=true;
    World->MarkPackageDirty();
 }
 return World->EditorViews.IsValidIndex(LVT_Perspective)?World->EditorViews[LVT_Perspective].CamPosition:FVector::ZeroVector;
}

AActor* UPVGImport::Scatter(UObject* Context,UStaticMesh* Mesh,const FString& Name,const TArray<FTransform>& Placements,int32 MaxDistance,bool Shadows){
 UWorld* World=GEngine->GetWorldFromContextObject(Context,EGetWorldErrorMode::ReturnNull);
 if(!World || !Mesh || !Placements.Num())return nullptr;
 AActor* A=World->SpawnActor<AActor>();
 A->SetActorLabel(Name,false);
 auto* C=NewObject<UInstancedStaticMeshComponent>(A,FName(TEXT("Placements")),RF_Transactional);
 A->SetRootComponent(C);
 A->AddInstanceComponent(C);
 C->SetMobility(EComponentMobility::Static);
 C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
 C->SetCanEverAffectNavigation(false);
 C->SetStaticMesh(Mesh);
 C->SetCastShadow(Shadows);
 if(MaxDistance>0)C->SetCullDistances(MaxDistance*90,MaxDistance*100);
 C->AddInstances(Placements,false,false,false);
 C->RegisterComponent();
 A->MarkPackageDirty();
 return A;
}
