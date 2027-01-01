#include "Passenger.h"
#include "AtlasFly.h"

namespace Passenger
{
// The passenger can hand over steering while looking around. Only the camera
// looks ahead around bends. The body walks every validated segment in order.
void FWalk::FollowStep(AAtlasFly& Fly,float Dt,float Dx,float Dy,bool Sprint,bool Slow)
{
 auto& G=Guide;
 if(!G.Following||G.Target<0||G.Pending||Riding>=0||Seat>=0||Dt<=0)return;
 if(G.Level!=Here)GuideStep();
 if(!G.Following||G.Level!=Here||G.Line.IsEmpty())return;
 const auto& Goal=Spots[G.Target];
 auto Trim=[&](){
    G.Line[0]=Pos;
    while(G.Line.Num()>=2&&G.Line[1].Equals(Pos,.000004)){
        G.Line.RemoveAt(1,1,EAllowShrinking::No);
    }
 };
 Trim();
 const bool End=G.Line.Num()<2;
 const double SpeedLimit=Fly.Prefs.GroundSpeed(Sprint,Slow);
 const double YawAtEnd=G.Leg>=0?Doors[G.Leg].Yaw:Goal.Yaw;
 double Heading=YawAtEnd;
 double PitchEnd=G.Leg>=0?-3.:Goal.Pitch;
 if(!End){
    V2 Look=Pos;
    double Ahead=FMath::Clamp(1.11+.473*G.Pace,1.2,3.41);
    for(int32 I=1;I<G.Line.Num()&&Ahead>0.;++I){
       V2 Edge=G.Line[I]-Look;
       double Length=Edge.Size();
       if(Length>Ahead){Look+=Edge*(Ahead/Length);break;}
       Look=G.Line[I];Ahead-=Length;
    }
    V2 To=Look-Pos;
    if(To.Size()<.042)To=G.Line[1]-Pos;
    Heading=FMath::RadiansToDegrees(FMath::Atan2(To.X,To.Y));
    if(G.Distance<1.28)Heading+=FMath::FindDeltaAngleDegrees(Heading,YawAtEnd)*.46*(1.-G.Distance/1.28);
    PitchEnd=-2.72;
 }
 if(FMath::Abs(Dx)+FMath::Abs(Dy)>.02){
    G.LookTime=1.65;
    Fly.Yaw=FMath::UnwindDegrees(Fly.Yaw+Dx*.113);
    Fly.Pitch=FMath::Clamp(Fly.Pitch+Dy*.113,-81.,81.);
 }else{
    G.LookTime=FMath::Max(0.,G.LookTime-Dt);
    if(G.LookTime<=0.){
       double Gap=FMath::FindDeltaAngleDegrees(double(Fly.Yaw),Heading);
       double MaxTurn=Dt*(Sprint?128.:93.);
       Fly.Yaw=FMath::UnwindDegrees(Fly.Yaw+FMath::Clamp(Gap*(1.-FMath::Exp(-Dt*5.3)), -MaxTurn,MaxTurn));
       Fly.Pitch=FMath::FInterpTo(Fly.Pitch,PitchEnd,Dt,3.82);
    }
 }
 if(End){
    Speed=G.Pace=Raised=0.;FootHeight=Height;Drift=V2::ZeroVector;OnBelt=false;
    Fly.SetActorLocationAndRotation(FVector(Pos.Y*100.,Pos.X*100.,(Floors[Here].Z+Height)*100.),FRotator(Fly.Pitch,Fly.Yaw,0.));
    G.AtEnd+=Dt;
    const double Gap=FMath::Abs(FMath::FindDeltaAngleDegrees(double(Fly.Yaw),YawAtEnd));
    if(G.AtEnd<.214||(G.LookTime<=0.&&Gap>3.7&&G.AtEnd<2.45))return;
    if(G.Leg<0){
       const int32 Connect=G.ConnectFlight,Dest=G.Target;
       Toast=TEXT("已到达    ")+Goal.Name;ToastAge=4.1f;G.Reset();
       if(Air.Paths.IsValidIndex(Connect)&&Air.Paths[Connect].Destination==Dest)
          StartBoarding(Fly,Connect,true);
    }else{
       const auto& D=Doors[G.Leg];
       if(D.From!=Here||!Pos.Equals(D.P,.012)){
          G.StopFollow();Toast=TEXT("请移到换层入口后继续");ToastAge=2.4f;return;
       }
       Board(Fly,G.Leg);G.Level=INDEX_NONE;G.AtEnd=G.LookTime=0.;
    }
    return;
 }
 double Gap=G.LookTime>0.?0.:FMath::Abs(FMath::FindDeltaAngleDegrees(double(Fly.Yaw),Heading));
 double Cruise=SpeedLimit*FMath::Clamp((110.-Gap)/83.,.117,1.);
 if(G.Line.Num()>2){
    const auto A=G.Line[1]-Pos,B=G.Line[2]-G.Line[1];
    const double Bend=.5*(1.-(A.GetSafeNormal()|B.GetSafeNormal()));
    Cruise*=1.-.75*Bend*FMath::Clamp(1.-A.Size()/(.65+G.Pace*.461),0.,1.);
 }
 Cruise=FMath::Min(Cruise,.423+FMath::Sqrt(4.8*FMath::Max(.0,G.Distance)));
 G.Pace=FMath::FInterpTo(G.Pace,Cruise,Dt,4.12);
 const double SpeedNow=FMath::Max(.111,G.Pace);
 double Available=Dt;
 for(int32 Hop=0;Hop<18&&Available>.000001&&G.Line.Num()>1;++Hop){
    const auto Delta=G.Line[1]-Pos;
    double Step=FMath::Min(Available,Delta.Size()/SpeedNow);
    // Allow for the belt velocity when setting ground speed. The shared
    // footstep controller still applies belt height, sound and all contacts.
    V2 Wish=Delta.GetSafeNormal(.000000000001)*SpeedNow-Conveyor();
    Drift=Wish;
    V2 Old=Pos;
    Footstep(Fly,Wish,float(Step),Sprint);
    const double Actual=V2::Distance(Old,Pos);
    if(Actual<Step*SpeedNow*.98||!Floors[Here].Contains(Pos)){
       G.StopFollow();Drift=V2::ZeroVector;Speed=0.;
       Toast=TEXT("前方受阻，已切回手动行走");ToastAge=2.41f;return;
    }
    G.Distance=FMath::Max(0.,G.Distance-Actual);
    Trim();Available-=Step;
 }
}
}
