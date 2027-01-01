"""Main terminal bus lounges, under the passenger piers indicated on the public plans."""
from inside.core import *
from inside import gates
from inside.mobility import lift
from inside.structure import *
from inside.counters import flights,hanging,poster
from inside.retail import washroom,service,shop,island
from inside.people import *
def dock(hi,lo,mid,xx,cy,angles,l=4.13):
    for row in [0,1,-1,2,-2,3,-3,4,-4,6,-6,8,-8,11,-11,14,-14,18,-18,22,-22,27,-27]:
        for x0 in [0,1.5,-1.5,2.75,-2.75,5.,-5.,7.,-7.,9.,-9.,12.,-12.]:
            for a in angles:
                x,y=xx+x0,cy+row
                f=hi.frame(x,y,a)
                chk=f.shape(0,.234,6.268,8.685)
                if not hi.can(chk,.24) or not lo.can(chk,.24):continue
                if mid is not hi and not mid.can(f.shape(0,1.98,5.84,4.74),.191):continue
                return f
    raise AssertionError((hi.id,'no connecting lift position',xx,cy))

def bus(hi,lo,mid,x0,x1,y,series,group,west):
    prefix='' if west else 'D'
    numbers=list(series)
    tag=(prefix+str(numbers[0])+' – '+prefix+str(numbers[-1])) if numbers else '国内远机位'
    short=hi is mid
    sig=1 if west else -1
    count=len(numbers) if numbers else 3
    half=8.159*count+12.76
    g=box(x0,y-half,x1,y+half)
    xx=(x0+x1)*.5
    lo.slabs=lo.slabs.union(g);lo.area=lo.area.union(g.buffer(-.28))
    lo.zone(g,tag+' 候机厅')
    lo.parts='Remote'
    outside(lo,g,5.328,IVORY,thin=.231)
    gap=abs(x1-x0)
    target=(x1 if west else x0)-5.161*sig
    f=dock(hi,lo,mid,target,y,[-90*sig,0,180,90*sig])
    # Both lift faces are outside the enclosed working levels.
    ret='3F  候机区' if not short else '2F  国内候机'
    lift(lo,hi,f.x,f.y,f.a,ret,'1F   '+tag,'Boarding Gates','Bus Gates',l=4.131)
    if hi!=mid:
        q=mid.frame(f.x,f.y,f.a)
        q.box(mid.use('panel','Remote'),0,2.057,mid.clear*.55,5.651,4.135,mid.clear*1.14,MIST)
        q.box(mid.use('m','Remote'),0,2.057,.116,5.771,4.238,.232,BASE)
        poster(mid,*q.xy(0,-.128),1.81,4.983,2.248,q.a,group%5)
        mid.block(q.shape(0,2.03,5.67,4.24),'1F lift shaft',check=True)
    key=lo.city+'Bus'+str(group)
    hi.mark(key,'下行 · '+tag,*f.xy(0,-6.123),-f.a,'transfer',1.377)
    lo.mark(key+'1F','远机位 · '+tag,*f.xy(0,-2.745),180.-f.a,'transfer')
    for side in [-1,1]:
        q=f.shift(side*2.913,2.055,a=90*side)
        q.sign(hi,0,-.046,1.84,3.736,1.177,tag,'Bus Gates   1F',ico='air',arrow='down',px=158)
    for i in range(count):
        gy=y+sig*((count-1)*.5-i)*16.318
        anchor=lo.frame(xx-(gap*.5-.683)*sig,gy,90*sig)
        if numbers:gates.podium(lo,anchor,prefix+str(numbers[i]),numbers[i],cap=3.852,remote=True)
        else:
            # The T2 1F diagram labels this room without a confirmed numbering sequence.
            # Use service counters with the public description, no guessed gate IDs.
            service(lo,*anchor.xy(0,-3.91),anchor.a,15,w=9.391,fit=True)
            hanging(lo,*anchor.xy(0,-6.243),3.734,6.842,.846,'国内远机位','Domestic Bus Gates',anchor.a,ico='air')
            for du in (2.709,4.601):lo.at(anchor,'EGate0',du,-4.713,fit=True)
        potted(lo,anchor.xy(6.317,-3.641))
        waiting(lo,*anchor.xy(0,-13.782),anchor.a,cols=3,rows=3,n=1 if west else 0,chance=.38,carp=0 if west else 3,pairing=True)
        waiting(lo,*anchor.xy(0,-gap+4.433),180+anchor.a,cols=3,rows=3,n=2 if west else 0,chance=.34,carp=0 if west else 3,pairing=True)
        if i%2==0:
            lo.at(anchor,'Recycle0',6.66,-8.58,fit=True)
            lo.at(anchor,'Drinking',6.68,-10.3,fit=True)
        if i%2==1:lo.at(anchor,'Totem0',-6.37,-6.62,fit=True)
        if i%2==0:
            q=anchor.xy(7.67,-19.771)
            if lo.can(bounds(*q,1.3,1.3),.6):column(lo,*q,5.021,.447)
        window=anchor.shift(0,-gap+.934,a=180)
        poster(lo,*window.p,2.521,7.771,2.246,window.a,(i+group)%5)
    for d0 in [-1,1]:
        a0=0 if d0==1 else 180
        py=y+d0*(half-7.43)
        if d0<0:
            washroom(lo,xx-7.16,py,a0,w=11.253,l=6.173,fit=True)
            service(lo,xx+6.542,py-1.526,a0,7,7.935,fit=True)
        else:
            shop(lo,xx+6.041,py,a0,11.8,6.284,(group+1)%3,fit=True)
            flights(lo,xx-7.142,py+2.052,2.57,a0,(int(not west)*2+int(group in (2,3,4))),w=6.061,h=2.825,posts=True)
        hanging(lo,xx+4.17*sig,y+d0*half*.47,3.617,6.419,.806,'候机区 · '+tag,'Bus Gates',a0,back=('电梯   /   中转','Lift   Transfer','lift','up'),ico='air')
    sx=xx+2.416*sig
    auto_paths(lo,(sx,y-half+10.45),(sx,y+half-10.872),39.)
    if group in [0,4]:
        picture(lo,68 if group==0 else 69,'远机位候机厅',(xx+(1.783 if west else 4.649)*sig,y-half+12.,1.645),(xx-6.653*sig,y+3.,2.712),82.)
def prepare(a,b,m,a1,b1):
    # Public T1 and T2 floor guides distinguish four T1 groups and the D group.
    for j,(cy,group) in enumerate([(1519.,range(200,204)),(1661.,range(251,259)),(1333.,range(208,213)),(1229.,range(213,217))]):
        bus(a,a1,m,-321.893,-289.26,cy,group,j,True)
    bus(b,b1,m,565.422,602.851,1447.04,range(228,233),4,False)
    bus(m,b1,m,565.422,602.851,1551.42,[],5,False)
