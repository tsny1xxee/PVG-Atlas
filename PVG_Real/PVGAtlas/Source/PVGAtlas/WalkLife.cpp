#include "Passenger.h"
#include "AtlasFly.h"
#include "Engine/World.h"
#include "Components/AudioComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Sound/SoundWaveProcedural.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Algo/BinarySearch.h"

namespace Passenger
{
void FWalk::Passengers(AAtlasFly& Fly,float Dt,bool Force)
{
 TSet<UInstancedStaticMeshComponent*> Dirty;
 const auto Centre=Fly.GetActorLocation()*.01;
 const double Clock=Fly.FilmFrames>0?Fly.CaptureIndex/30.:Fly.bCapture?Fly.CaptureIndex*.237:Time;
 for(const auto& M:Motion){
   auto* IS=M.Mesh.Get();
   if(!IS||M.Index>=IS->GetInstanceCount())continue;
   if(!Force&&FMath::Abs(M.Alt-Centre.Z)>13.)continue;
   if(FVector2D::DistSquared((M.A+M.B)*.5,Active?Pos:V2(Centre.Y,Centre.X))>(M.Path.IsEmpty()?16384.:11449.))continue;
   V2 P,Direction;
   double H=M.Alt;
   if(M.Path.Num()>1){
       double L=M.Lengths.Last(),Dist=FMath::Fmod(M.Phase*L+Clock*M.Speed,L);
       int Id=FMath::Clamp(Algo::UpperBound(M.Lengths,Dist),1,M.Path.Num()-1);
       double R=(Dist-M.Lengths[Id-1])/FMath::Max(.0001,M.Lengths[Id]-M.Lengths[Id-1]);
       P=FMath::Lerp(M.Path[Id-1],M.Path[Id],R);
       Direction=M.Path[Id]-M.Path[Id-1];
   }else{
       double L=FMath::Max(.1,V2::Distance(M.A,M.B));
       double Time0=L/M.Speed,Period=2.*(Time0+1.92);
       double Phase=FMath::Fmod(M.Phase*Period+Clock,Period);
       bool Back=Phase>Period*.5;
       double T=Back?Phase-Period*.5:Phase;
       // Ease in and out over the first and last 55 centimetres. The integrated
       // distance controls each leg, so the feet stop while the person is turning.
       double U=FMath::Min(1.,T/Time0);
       const double Ramp=FMath::Min(.161,.55/L);
       double Strength=FMath::Min3(1.,U/Ramp,(1.-U)/Ramp);
       U=(U<Ramp?U*U/(2.*Ramp):U>1.-Ramp?(1.-Ramp)-(1.-U)*(1.-U)/(2.*Ramp):U-.5*Ramp)/(1.-Ramp);
       const double GaitLength=1.306*M.Scale.Z*(.982+.057*M.Phase);
       const double Phase0=UE_DOUBLE_PI*FMath::Fmod((U*L)/GaitLength+M.Phase,1.);
       IS->SetCustomDataValue(M.Index,0,float(Phase0),false);
       IS->SetCustomDataValue(M.Index,1,float(Strength),false);
       Direction=Back?M.A-M.B:M.B-M.A;
       double Turn=FMath::Clamp((T-Time0)/1.92,0.,1.);
       P=FMath::Lerp(M.A,M.B,Back?1.-U:U);
       Direction=Direction.GetRotated(Turn*Turn*(3.-2.*Turn)*180.);
       // Nearest pedestrian sidesteps the user, provided there is physical clearance.
       if(Active&&M.Floor==Here&&V2::DistSquared(P,Pos)<3.24){
           V2 N=V2(Direction.Y,-Direction.X).GetSafeNormal();
           if(((P-Pos)|N)<0.)N=-N;
           double Amount=FMath::Clamp((1.76-V2::Distance(P,Pos))*.702,0.,.782);
           V2 Avoid=P;Floors[Here].Advance(Avoid,N*Amount);
           if(V2::DistSquared(Avoid,Pos)<.488){
               V2 Other=P;Floors[Here].Advance(Other,-N*Amount);
               if(V2::DistSquared(Other,Pos)>V2::DistSquared(Avoid,Pos)+.024)Avoid=Other;
           }
           P=Avoid;
       }
   }
   auto Rot=FRotator(0.,FMath::RadiansToDegrees(FMath::Atan2(Direction.X,Direction.Y)),0.);
   IS->UpdateInstanceTransform(M.Index,FTransform(Rot,FVector(P.Y*100.,P.X*100.,H*100.),M.Scale),true,false,true);
   Dirty.Add(IS);
 }
 for(auto* C:Dirty)C->MarkRenderStateDirty();
}
void FWalk::LoadSounds(AAtlasFly& Fly)
{
 HasAudio=true;
 if(!Fly.GetWorld()||!Fly.GetWorld()->AllowAudioPlayback())return;
 const TCHAR* Names[]={TEXT("crowd"),TEXT("ventilation"),TEXT("rollers"),TEXT("step_rubber"),TEXT("step_stone"),TEXT("bell"),TEXT("train"),
   TEXT("pa_welcome"),TEXT("pa_hall"),TEXT("pa_gate"),TEXT("pa_path"),TEXT("pa_bags"),TEXT("pa_rail"),
   TEXT("step_stone2"),TEXT("step_stone3"),TEXT("step_rubber2"),TEXT("step_rubber3")};
 for(auto Name:Names){
    const FString File=FPaths::ProjectContentDir()/TEXT("PassengerData")/(FString(TEXT("S_"))+Name+TEXT(".wav"));
    TArray<uint8> Raw;
    if(!FFileHelper::LoadFileToArray(Raw,*File)||Raw.Num()<1024||FMemory::Memcmp(Raw.GetData(),"RIFF",4)!=0||FMemory::Memcmp(Raw.GetData()+36,"data",4)!=0)continue;
    if(Raw[20]!=1||Raw[21]!=0||Raw[34]!=16||(Raw[22]!=1&&Raw[22]!=2)||Raw[24]!=192||Raw[25]!=93)continue;
    FSound& S=Sounds.Add(Name);
    S.Channels=Raw[22];
    S.PCM.SetNumUninitialized((Raw.Num()-44)/2);
    FMemory::Memcpy(S.PCM.GetData(),Raw.GetData()+44,S.PCM.Num()*sizeof(int16));
 }
 // Exactly one permanent source. Only the game thread touches per-sample cursors
 // and only QueueAudio transfers immutable stereo blocks to the mixer thread.
 auto* Output=NewObject<UAudioComponent>(&Fly);
 auto* W=NewObject<USoundWaveProcedural>(Output);
 W->SetSampleRate(24000);W->NumChannels=2;W->Duration=INDEFINITELY_LOOPING_DURATION;
 W->bLooping=false;W->VirtualizationMode=EVirtualizationMode::PlayWhenSilent;
 Output->bAutoActivate=false;Output->bAllowSpatialization=false;Output->bAutoDestroy=false;
 Output->SetSound(W);Fly.AddInstanceComponent(Output);Output->RegisterComponent();
 Wave=W;Mixer=Output;
 Mix();Output->Play();
 UE_LOG(LogTemp,Display,TEXT("PVG_AMBIENCE PCM=%d"),Sounds.Num());
}
void FWalk::Sample(FString Name,float Factor)
{
 if(Muted||(QuietPA&&Name.StartsWith(TEXT("pa_"))))return;
 if(Name.StartsWith(TEXT("step_"))&&FootNo%3)Name+=FString::FromInt(FootNo%3+1);
 auto* S=Sounds.Find(Name);
 if(!S)return;
 S->Cursor=0.;S->Rate=Name.StartsWith(TEXT("step_"))?.944+.0276*(FootNo%5):1.;
 S->Volume=Factor;S->Gain=0.f;S->Loop=false;S->Running=true;
}
void FWalk::Mix()
{
 if(!Wave.IsValid())return;
 // Keep a short lead and avoid an unbounded queue on paused or virtualized devices.
 int32 Frames=FMath::Clamp(2176-Wave->GetAvailableAudioByteCount()/4,0,2176);
 if(Frames<256)return;
 const int32 N=Frames*2;
 Bus.Reset();Bus.AddZeroed(N);
 for(auto& V:Sounds){
    auto& S=V.Value;
    if(!S.Running)continue;
    const int32 Count=S.PCM.Num()/S.Channels;
    if(Count<2)continue;
    const bool Rolling=V.Key==TEXT("train")&&Count>200000&&InTrain;
    // Extend the middle of the recorded roll with an equal-power overlap.
    // On arrival the stored deceleration tail is allowed to run out.
    const bool Coast=Rolling&&Riding>=0&&Doors[Riding].Duration-Travel>4.83;
    constexpr int32 Merge=7200,In=102720,Out=181440;
    const double Smoothing=S.Loop?.000217:.00831;
    const auto* Data=S.PCM.GetData();
    for(int32 K=0;K<N;K+=2){
        if(Coast&&S.Cursor>=Out)S.Cursor-=Out-In-Merge;
        if(S.Cursor>=Count){
            if(S.Loop)S.Cursor-=Count;
            else{S.Running=false;S.Gain=0.;break;}
        }
        S.Gain+=float((S.Fade-S.Gain)*Smoothing);
        const int32 Frame=int32(S.Cursor);
        const float T=float(S.Cursor-Frame);
        const int32 I=Frame*S.Channels;
        int32 J=I+S.Channels;
        if(J>=S.PCM.Num())J=S.Loop?0:I;
        float Left=float(Data[I])+T*(Data[J]-Data[I]);
        float Right=S.Channels==2?float(Data[I+1])+T*(Data[J+1]-Data[I+1]):Left;
        if(Coast&&Frame>=Out-Merge&&Frame<Out){
            const int32 Pair=(In+Frame-Out+Merge)*S.Channels;
            const float T0=float(Frame-Out+Merge)/float(Merge);
            const float MixA=FMath::Cos(UE_HALF_PI*T0),MixB=FMath::Sin(UE_HALF_PI*T0);
            Left=Left*MixA+Data[Pair]*MixB;
            Right=Right*MixA+Data[Pair+S.Channels-1]*MixB;
        }
        Bus[K]+=Left*S.Gain;Bus[K+1]+=Right*S.Gain;
        S.Cursor+=S.Rate;
    }
 }
 MixBuffer.SetNumUninitialized(N);
 for(int32 K=0;K<N;++K){
    Peaks=FMath::Max(Peaks,FMath::RoundToInt(FMath::Abs(Bus[K])));
    MixBuffer[K]=int16(FMath::Clamp(FMath::RoundToInt(Bus[K]),-32766,32766));
 }
 Wave->QueueAudio(reinterpret_cast<const uint8*>(MixBuffer.GetData()),N*2);
 ++Queues;
}
void FWalk::StopNotice()
{
 for(auto& Clip:Sounds){
    if(!Clip.Key.StartsWith(TEXT("pa_"))&&Clip.Key!=TEXT("train"))continue;
    Clip.Value.Running=false;Clip.Value.Gain=0.;
 }
}
void FWalk::PlaySounds(AAtlasFly& Fly,float Dt)
{
 if(!HasAudio)LoadSounds(Fly);
 if(Sounds.IsEmpty())return;
 const bool Train=Riding>=0&&Doors[Riding].Kind==TEXT("train");
 const bool Stairs=Riding>=0&&Doors[Riding].Kind==TEXT("stairs");
 const bool Bags=Header.Contains(TEXT("行李"))||Header.Contains(TEXT("转盘"));
 const bool Hall=Header.Contains(TEXT("值机"))||Header.Contains(TEXT("出发"))||Header.Contains(TEXT("迎客"));
 const bool Gate=Header.Contains(TEXT("候机"))||Header.Contains(TEXT("登机口"))||Header.Contains(TEXT("休息"));
 const bool Quiet=Header.Contains(TEXT("母婴"))||Header.Contains(TEXT("婴幼"))||Header.Contains(TEXT("博物馆"))||Header.Contains(TEXT("卫生间"));
 const bool Walkway=OnBelt||Header.Contains(TEXT("五洲"))||Header.Contains(TEXT("交通中心"));
 StepStone=Outside()?Body.Kind!=EGround::Grass&&Body.Kind!=EGround::Soil:!Gate||Bags;
 const auto& Levels=Fly.Prefs.V;
 float K=Muted?0.f:(Fly.IsNavigating()?.423f:1.f)*Levels[AtlasPrefs::Volume]*.01f;
 if(Train!=InTrain){
    InTrain=Train;
    StopNotice();
    if(Train){Sample(TEXT("train"),.283f);Sample(TEXT("pa_rail"),.334f);}
    UntilPA=44.;
 }
 if(Indoors()&&!Air.Open()&&!Muted&&!QuietPA&&!Train&&Riding<0&&!Fly.IsNavigating()&&!Fly.Prefs.Open&&!Quiet&&Floors[Here].Z>0.&&((UntilPA-=Dt)<=0.)){
    FString Next=Announced==0?TEXT("pa_welcome"):TEXT("pa_hall");
    if(Bags)Next=TEXT("pa_bags");else if(Walkway)Next=TEXT("pa_path");else if(Gate)Next=TEXT("pa_gate");
    if(Next==PreviousPA)Next=Next==TEXT("pa_hall")?TEXT("pa_welcome"):TEXT("pa_hall");
    Sample(Next,Gate?.258f:.287f);
    PreviousPA=Next;
    ++Announced;
    UntilPA=64.+FMath::Fmod(Announced*17.75,32.);
    UE_LOG(LogTemp,Display,TEXT("PVG_NOTICE %s"),*Next);
 }
 bool Voice=false;
 for(auto& Clip:Sounds){
    auto& S=Clip.Value;
    if(!S.Running||S.Loop)continue;
    bool Ann=Clip.Key.StartsWith(TEXT("pa_"));
    if((Ann&&QuietPA)||Muted){
       S.Running=false;S.Gain=0.;continue;
    }
    const int32 Channel=Ann?AtlasPrefs::Voice:Clip.Key.StartsWith(TEXT("step_"))?AtlasPrefs::Steps:AtlasPrefs::Ambient;
    Voice|=Ann&&Levels[Channel]>0;
    S.Fade=K*S.Volume*(Ann&&Quiet?.364f:1.f)*Levels[Channel]*.01f;
    if(Train&&Clip.Key==TEXT("train")){
       S.Rate=.73+Shuttle.Motor*.27;
       S.Fade*=float(.52+.48*Shuttle.Motor);
    }
 }
 auto Amb=[&](const FString& Name,float Gain){
    auto* S=Sounds.Find(Name);
    if(!S)return;
    S->Loop=true;S->Running=true;S->Fade=K*Gain*Levels[AtlasPrefs::Ambient]*.01f;
 };
 const float Duck=Voice?.721f:1.f;
 float Level=Train?.018f:Quiet?.042f:Hall?.205f:Gate?.112f:Walkway?.142f:.169f;
 if(Air.Open())Level=Air.Paths[Air.Active].Stage(Air.Hit)>=3?.016f:.044f;
 Level*=1.f-.257f*Fly.Darkness;
 Amb(TEXT("crowd"),Outside()?0.f:Duck*Level*float(.94+.063*FMath::Sin(Time*.139)));
 Amb(TEXT("ventilation"),Outside()?0.f:Air.Open()?.109f:Train?.024f:.053f);
 Amb(TEXT("rollers"),Duck*((Stairs||OnBelt)?.118f:Bags?.149f:0.f));
 Mix();
}
}

