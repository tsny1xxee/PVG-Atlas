#include "Passenger.h"
#include "AtlasFly.h"
#include "GameFramework/PlayerController.h"
#include "InputCoreTypes.h"

namespace Passenger
{
int32 FBoardPath::BoardingAisle(int32 Row,int32 Seat)const
{
 if(!Rows.IsValidIndex(Row)||!Rows[Row].X.IsValidIndex(Seat))return -1;
 double Nearest=1.e6;
 int32 Choice=-1;
 for(int32 I=0;I<Aisles.Num();++I){
    const double Dist=FMath::Abs(Rows[Row].X[Seat]-Aisles[I]);
    if(Dist<Nearest&&SeatClear(Row,Seat,Aisles[I])){
       Nearest=Dist;Choice=I;
    }
 }
 return Choice;
}

V2 FBoardPath::SeatSlot(int32 Row,int32 Seat,int32 First)const
{
 // Align the centre of each bank with the corresponding cabin windows.
 const double X=Rows[Row].X[Seat];
 const double Magnify=Wide()?(Radius>2.78?123.:129.):191.;
 return V2(418.+X*Magnify,157.+47.*double(Row-First));
}

FString FBoarding::GoalCode()const
{
 if(Open()&&Paths[Active].Rows.IsValidIndex(GoalRow))return Paths[Active].Rows[GoalRow].Seat(GoalSeat);
 return TEXT("6A");
}
void FBoarding::MarkGoal()
{
 if(!Open())return;
 MarkRow=GoalRow;MarkSeat=GoalSeat;Hot=-1;
 TopRow=FMath::Clamp(MarkRow-PageRows/2,0,FMath::Max(0,Paths[Active].Rows.Num()-PageRows));
}

void FWalk::SeatMenu(AAtlasFly& Fly,APlayerController* PC,V2 Local,bool Mouse)
{
 if(!Air.Open())return;
 const auto& D=Air.Paths[Air.Active];
 auto Key=[PC](FKey K){return PC->WasInputKeyJustPressed(K);};
 const bool Click=Mouse&&Key(EKeys::LeftMouseButton);
 const bool Prev=Click&&Local.Y>=571.&&Local.Y<631.&&Local.X>=851.&&Local.X<1030.;
 const bool Next=Click&&Local.Y>=571.&&Local.Y<631.&&Local.X>=1046.&&Local.X<1228.;
 const bool Go=Click&&Local.Y>=647.&&Local.Y<706.&&Local.X>=851.&&Local.X<1228.;
 const int32 Page=(Next||Key(EKeys::PageDown))-(Prev||Key(EKeys::PageUp));
 const int32 Vertical=(Key(EKeys::Down)||Key(EKeys::MouseScrollDown))-(Key(EKeys::Up)||Key(EKeys::MouseScrollUp));
 const int32 Across=Key(EKeys::Right)-Key(EKeys::Left);
 const int32 Last=D.Rows.Num()-1,Size=FBoarding::PageRows;
 if(Page||Vertical){
    double X=D.Rows[Air.MarkRow].X[Air.MarkSeat];
    const int32 Step=(Page>0||Vertical>0)?1:-1;
    int32 New=FMath::Clamp(Air.MarkRow+Page*Size+Vertical,0,Last);
    for(;D.Rows.IsValidIndex(New);New+=Step){
       const auto& R=D.Rows[New];
       int32 Found=-1;double Best=1.e6;
       for(int32 Index:R.Available){
          double Dist=FMath::Abs(X-R.X[Index]);
          if(Dist<Best&&D.BoardingAisle(New,Index)>=0){Found=Index;Best=Dist;}
       }
       if(Found>=0){
          Air.MarkRow=New;Air.MarkSeat=Found;break;
       }
    }
    if(Page)Air.TopRow=FMath::Clamp(Air.TopRow+Page*Size,0,FMath::Max(0,Last+1-Size));
    Air.TopRow=FMath::Clamp(Air.TopRow,FMath::Max(0,Air.MarkRow-Size+1),Air.MarkRow);
 }
 if(Across){
    int32 N=D.Rows[Air.MarkRow].X.Num();
    for(int32 I=1;I<N;++I){
       int32 J=(Air.MarkSeat+N+I*Across)%N;
       if(D.BoardingAisle(Air.MarkRow,J)>=0){Air.MarkSeat=J;break;}
    }
 }
 bool Confirm=Key(EKeys::Enter)||Key(EKeys::SpaceBar)||Go;
 Air.Hot=-1;
 if(Mouse){
    bool Button=Local.Y>=571.&&Local.Y<706.&&Local.X>=851.&&Local.X<1228.;
    for(int32 I=Air.TopRow;I<=FMath::Min(Last,Air.TopRow+Size-1);++I){
       const auto& R=D.Rows[I];
       for(int32 J=0;J<R.X.Num();++J){
          const V2 Dist=Local-D.SeatSlot(I,J,Air.TopRow);
          if(FMath::Abs(Dist.X)>21.||FMath::Abs(Dist.Y)>19.)continue;
          Air.Hot=I*16+J;
          if(D.BoardingAisle(I,J)<0)continue;
          Button=true;
          if(Click){Air.MarkRow=I;Air.MarkSeat=J;Confirm=true;}
       }
    }
    PC->CurrentMouseCursor=Button?EMouseCursor::Hand:EMouseCursor::Default;
 }
 if(!Confirm||D.BoardingAisle(Air.MarkRow,Air.MarkSeat)<0)return;
 Panel(Fly,PC,0);Fly.Info=true;
 Air.ContinueTo=-1;Air.GoalRow=Air.MarkRow;Air.GoalSeat=Air.MarkSeat;
 Air.Jump=0.;Air.Look=0.;
 if(Air.Seated){
    if(Air.Row==Air.GoalRow&&Air.Seat==Air.GoalSeat&&!Air.Standing)return;
    Air.Inward=Air.Standing=true;Air.Outward=false;
 }else if(Air.Validated)Air.Plan(Pos,false);
 else{Air.Inward=true;Air.Outward=false;}
}
}
