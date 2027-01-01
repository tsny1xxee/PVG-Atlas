#include "GroundMesh.h"
#include "Misc/Paths.h"
#include "Misc/FileHelper.h"

namespace Passenger
{
namespace GroundData
{
// Fixed little-endian records from BuildTools/ground_mesh.py. No native
// FVector or pointer sizes are written to the file.
struct FXYZ {
 float X,Y,Z;
 FVector V()const{return FVector(X,Y,Z);}
};
struct FHeader {
 char Magic[4];
 uint32 Version,Vertices,Triangles,Nodes,Placements,Root,Kinds;
};
struct FFace {uint32 A,B,C;};
struct FNode {
 FXYZ Low,High;
 uint32 First,Count;
 bool Touches(const FVector& L,const FVector& H)const{
    return Low.X<=H.X&&Low.Y<=H.Y&&Low.Z<=H.Z&&High.X>=L.X&&High.Y>=L.Y&&High.Z>=L.Z;
 }
};
struct FInstance {
 FXYZ At;
 float Cosine,Sine;
 FXYZ Scale;
 uint32 Root;
 EGround Kind;
 FVector Apply(const FXYZ& P)const{
    const double X=double(P.X)*Scale.X,Y=double(P.Y)*Scale.Y;
    return FVector(At.X+X*Cosine+Y*Sine,At.Y+Y*Cosine-X*Sine,At.Z+double(P.Z)*Scale.Z);
 }
};
static_assert(sizeof(FHeader)==32&&sizeof(FXYZ)==12&&sizeof(FFace)==12&&sizeof(FNode)==32&&sizeof(FInstance)==40);

struct FData {
 const FHeader& Header;
 const FXYZ* V;
 const FFace* Faces;
 const FNode* Nodes;
 const FInstance* Objects;
 explicit FData(const uint8* Buf):
   Header(*reinterpret_cast<const FHeader*>(Buf)),V(reinterpret_cast<const FXYZ*>(Buf+sizeof(FHeader))),
   Faces(reinterpret_cast<const FFace*>(V+Header.Vertices)),Nodes(reinterpret_cast<const FNode*>(Faces+Header.Triangles)),
   Objects(reinterpret_cast<const FInstance*>(Nodes+Header.Nodes)){}
 template<typename FVisitor>
 void Visit(uint32 Root,const FVector& Lo,const FVector& Hi,FVisitor&& Collect)const{
    uint32 Stack[48];
    int32 Size=1;Stack[0]=Root;
    while(Size>0){
       const FNode& N=Nodes[Stack[--Size]];
       if(!N.Touches(Lo,Hi))continue;
       if(N.Count>0){
          for(uint32 I=N.First;I<N.First+N.Count;++I)Collect(I);
       }else{
          if(Size+2>UE_ARRAY_COUNT(Stack))return;
          Stack[Size++]=N.First;Stack[Size++]=N.First+1;
       }
    }
 }
};
static bool Valid(const TArray<uint8>& Raw)
{
 if(Raw.Num()<int32(sizeof(FHeader)))return false;
 const FHeader& H=*reinterpret_cast<const FHeader*>(Raw.GetData());
 if(FMemory::Memcmp(H.Magic,"PVGC",4)||H.Version!=1||H.Kinds!=uint32(EGround::Count)||!H.Root||H.Root>=H.Nodes)return false;
 const uint64 Size=sizeof(FHeader)+sizeof(FXYZ)*uint64(H.Vertices)+sizeof(FFace)*uint64(H.Triangles)
                   +sizeof(FNode)*uint64(H.Nodes)+sizeof(FInstance)*uint64(H.Placements);
 if(Size!=uint64(Raw.Num()))return false;
 const FData D(Raw.GetData());
 for(uint32 I=0;I<H.Triangles;++I){
    const auto& T=D.Faces[I];
    if(T.A>=H.Vertices||T.B>=H.Vertices||T.C>=H.Vertices)return false;
 }
 for(uint32 I=0;I<H.Nodes;++I){
    const auto& N=D.Nodes[I];
    if(N.Count){
       if(uint64(N.First)+N.Count>(I>=H.Root?H.Placements:H.Triangles))return false;
    }else if(N.First<=I||uint64(N.First)+1>=(I>=H.Root?H.Nodes:H.Root))return false;
 }
 for(uint32 I=0;I<H.Placements;++I){
    const auto& M=D.Objects[I];
    if(M.Root>=H.Root||M.Kind<=EGround::None||M.Kind>=EGround::Count||M.Scale.V().GetMin()<=0.)return false;
 }
 return true;
}
}

bool FGroundMesh::Load()
{
 const double StartTime=FPlatformTime::Seconds();
 const FString File=FPaths::ProjectContentDir()/TEXT("PassengerData/PVG_Ground.bin");
 if(!FFileHelper::LoadFileToArray(Bytes,*File)||!GroundData::Valid(Bytes)){
    Bytes.Empty();
    UE_LOG(LogTemp,Error,TEXT("PVG_GROUND missing or invalid collision mesh %s"),*File);
    return false;
 }
 const auto& H=*reinterpret_cast<const GroundData::FHeader*>(Bytes.GetData());
 UE_LOG(LogTemp,Display,TEXT("PVG_GROUND faces=%u instances=%u nodes=%u loaded=%.3fs"),H.Triangles,H.Placements,H.Nodes,FPlatformTime::Seconds()-StartTime);
 return true;
}

void FGroundMesh::Gather(FVector2D P,double Reach,double Low,double High,TArray<FGroundFace>& Out)const
{
 using namespace GroundData;
 Out.Reset();
 if(!Ready()||Low>High)return;
 const FData D(Bytes.GetData());
 const FVector Lo(P.X-Reach,P.Y-Reach,Low),Hi(P.X+Reach,P.Y+Reach,High);
 D.Visit(D.Header.Root,Lo,Hi,[&](uint32 Id){
    const auto& M=D.Objects[Id];
    const double X=P.X-M.At.X,Y=P.Y-M.At.Y;
    const double U=X*M.Cosine-Y*M.Sine,V=X*M.Sine+Y*M.Cosine;
    const double R=Reach*(FMath::Abs(M.Cosine)+FMath::Abs(M.Sine))+.002;
    const FVector L((U-R)/M.Scale.X,(V-R)/M.Scale.Y,(Low-M.At.Z-.002)/M.Scale.Z);
    const FVector H((U+R)/M.Scale.X,(V+R)/M.Scale.Y,(High-M.At.Z+.002)/M.Scale.Z);
    D.Visit(M.Root,L,H,[&](uint32 K){
       const auto& F=D.Faces[K];
       const auto& A=D.V[F.A];const auto& B=D.V[F.B];const auto& C=D.V[F.C];
       if(FMath::Max3(A.Z,B.Z,C.Z)<L.Z||FMath::Min3(A.Z,B.Z,C.Z)>H.Z||
          FMath::Max3(A.X,B.X,C.X)<L.X||FMath::Min3(A.X,B.X,C.X)>H.X||
          FMath::Max3(A.Y,B.Y,C.Y)<L.Y||FMath::Min3(A.Y,B.Y,C.Y)>H.Y)return;
       Out.Add({M.Apply(A),M.Apply(B),M.Apply(C),M.Kind});
    });
 });
}

static FVector2D GroundXY(const FVector& P){return {P.X,P.Y};}
static double AlongEdge(FVector2D P,FVector2D A,FVector2D B)
{
 const auto AB=B-A;
 return FMath::Clamp(((P-A)|AB)/FMath::Max(AB.SizeSquared(),1.e-14),0.,1.);
}

bool FGroundFace::Sample(FVector2D P,double Edge,double& Z,bool Foot)const
{
 const FVector X=B-A,Y=C-A,N=X^Y;
 // Roof strips have both winding orders. Only near-vertical faces are
 // walls. Do not climb a tall facade by tracing the top of its projection.
 if(FMath::Abs(N.Z)<1.e-10||(Foot&&N.Z*N.Z<.36*N.SizeSquared()))return false;
 const FVector2D D=P-GroundXY(A);
 const double S=(D.X*Y.Y-D.Y*Y.X)/N.Z,T=(X.X*D.Y-X.Y*D.X)/N.Z;
 if(S>=-1.e-8&&T>=-1.e-8&&S+T<=1.00000001){
    Z=A.Z+S*X.Z+T*Y.Z;return true;
 }
 if(Edge<=0.)return false;
 double Best=Edge*Edge;
 bool Hit=false;
 auto Side=[&](const FVector& U,const FVector& V){
    const auto Start=GroundXY(U),End=GroundXY(V);
    const double Alpha=AlongEdge(P,Start,End);
    const double Dist=FVector2D::DistSquared(P,Start+(End-Start)*Alpha);
    if(Dist<Best){Best=Dist;Z=FMath::Lerp(U.Z,V.Z,Alpha);Hit=true;}
 };
 Side(A,B);Side(B,C);Side(C,A);
 return Hit;
}

FSupport FGroundMesh::Below(const TArray<FGroundFace>& Faces,FVector2D P,double Limit,double Rim)
{
 FSupport Result;
 for(const auto& Tri:Faces){
    if(FMath::Min3(Tri.A.Z,Tri.B.Z,Tri.C.Z)>Limit||FMath::Max3(Tri.A.Z,Tri.B.Z,Tri.C.Z)<Result.Z)continue;
    double H=0.;
    if(!Tri.Sample(P,Rim,H,true)||H>Limit||H<Result.Z)continue;
    Result={H,Tri.Kind};
 }
 return Result;
}
double FGroundMesh::Ceiling(const TArray<FGroundFace>& Faces,FVector2D P,double Above)
{
 double Best=1.e10;
 for(const auto& Tri:Faces){
    double H=0.;
    if(FMath::Max3(Tri.A.Z,Tri.B.Z,Tri.C.Z)<Above||FMath::Min3(Tri.A.Z,Tri.B.Z,Tri.C.Z)>Best)continue;
    if(Tri.Sample(P,.18,H,false)&&H>=Above&&H<Best)Best=H;
 }
 return Best;
}

bool FGroundFace::Slide(FVector2D From,FVector2D& To,double Low,double High,double R)const
{
 if(FMath::Max3(A.Z,B.Z,C.Z)<=Low||FMath::Min3(A.Z,B.Z,C.Z)>=High)return false;
 // Clip the triangle to the occupied height first. Projecting a whole
 // overpass onto the road below it would turn the bridge into a solid wall.
 FVector2D Poly[8];
 int32 Count=0;
 auto Clip=[&](const FVector& U,const FVector& V){
    if(U.Z>=Low&&U.Z<=High)Poly[Count++]=GroundXY(U);
    if(U.Z<V.Z){
       if(U.Z<Low&&V.Z>Low)Poly[Count++]=GroundXY(U+(V-U)*((Low-U.Z)/(V.Z-U.Z)));
       if(U.Z<High&&V.Z>High)Poly[Count++]=GroundXY(U+(V-U)*((High-U.Z)/(V.Z-U.Z)));
    }else if(U.Z>V.Z){
       if(U.Z>High&&V.Z<High)Poly[Count++]=GroundXY(U+(V-U)*((High-U.Z)/(V.Z-U.Z)));
       if(U.Z>Low&&V.Z<Low)Poly[Count++]=GroundXY(U+(V-U)*((Low-U.Z)/(V.Z-U.Z)));
    }
 };
 Clip(A,B);Clip(B,C);Clip(C,A);
 if(!Count)return false;
 // Each lateral substep is shorter than one quarter of the body radius.
 // Stop at the tangent plane of the nearest point, retaining sideways motion.
 FVector2D Offset=FVector2D::ZeroVector;
 double Best=1.e20;
 for(int32 I=0,J=Count-1;I<Count;J=I++){
    const auto U=Poly[J],V=Poly[I];
    const auto Delta=From-(U+(V-U)*AlongEdge(From,U,V));
    const double D=Delta.SizeSquared();
    if(D<Best){Best=D;Offset=Delta;}
 }
 if(Best<1.e-14||Best>FMath::Square(R+.08))return false;
 const double Dist=FMath::Sqrt(Best);
 const auto Normal=Offset/Dist;
 // If flight ended inside an object, permit escape, never drag the camera
 // sideways on V or allow the player to walk further into the obstacle.
 const double Into=((To-From)|Normal)+FMath::Max(0.,Dist-R);
 if(Into>=-1.e-8)return false;
 To-=Normal*Into;
 return true;
}

FVector2D FGroundMesh::Move(const TArray<FGroundFace>& Faces,FVector2D P,FVector2D Delta,double Z,bool InAir)
{
 auto To=P+Delta;
 if(Delta.IsNearlyZero(1.e-9))return To;
 const double Low=Z+(InAir?.045:Step),High=Z+Head-.005;
 for(int32 Pass=0;Pass<4;++Pass){
    bool Hit=false;
    for(const auto& Tri:Faces)Hit|=Tri.Slide(P,To,Low,High,Radius);
    if(!Hit||To.Equals(P,.000001))break;
 }
 return To;
}

const TCHAR* FGroundMesh::Label(EGround Kind,double Z)
{
 switch(Kind){
    case EGround::R17R:return TEXT("跑道   17R / 35L");
    case EGround::R17L:return TEXT("跑道   17L / 35R");
    case EGround::R16R:return TEXT("跑道   16R / 34L");
    case EGround::R16L:return TEXT("跑道   16L / 34R");
    case EGround::R15:return TEXT("跑道   15 / 33");
    case EGround::Grass:return TEXT("草地");
    case EGround::Soil:return TEXT("场地");
    case EGround::Water:return TEXT("水面边界");
    case EGround::Taxi:return TEXT("滑行道");
    case EGround::Apron:return TEXT("停机坪");
    case EGround::Road:case EGround::Bridge:return Z>1.?TEXT("高架道路"):Z< -1.?TEXT("下穿道路"):TEXT("道路与广场");
    case EGround::T1:return Z>16.?TEXT("T1   航站楼屋顶"):TEXT("T1   楼前");
    case EGround::T2:return Z>16.?TEXT("T2   航站楼屋顶"):TEXT("T2   楼前");
    case EGround::S1:return Z>11.?TEXT("S1   卫星厅屋顶"):TEXT("S1   卫星厅");
    case EGround::S2:return Z>11.?TEXT("S2   卫星厅屋顶"):TEXT("S2   卫星厅");
    case EGround::T3:return Z>16.?TEXT("T3   屋顶 · 在建"):TEXT("T3   在建");
    case EGround::Transit:return TEXT("交通设施");
    case EGround::Deck:return TEXT("航站楼平台");
    case EGround::Gate:return TEXT("登机桥");
    case EGround::Plane:return TEXT("飞机");
    case EGround::Vehicle:return TEXT("车辆");
    case EGround::Building:return TEXT("建筑平台");
    case EGround::Tree:case EGround::Fixture:return TEXT("场地设施");
    default:return TEXT("机场上空");
 }
}
}
