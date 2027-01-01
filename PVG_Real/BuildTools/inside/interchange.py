"""The three through galleries (north, central and south) and the rail interchange landside."""
from inside.core import *
from inside.arrivals import PASSAGES
from inside.structure import rim,partitions,civic,tactile,carpet
from inside.mobility import walkway
from inside.people import potted,guest,trolleys,waiting,auto_paths
from inside.retail import shop,island,washroom,service
from inside.counters import poster,hanging,flights
from inside.board import AZURE,INK
def make(d,base):
    d.parts='Interchange'
    names=['五洲南路','五洲中路','五洲北路']
    en=['Wuzhou South','Wuzhou Central','Wuzhou North']
    for x in [118.465,130.223,134.785,148.624]:
        partitions(d,x,1216.,1595.18,[(y-9.034,y+9.034) for y in PASSAGES],5.631,.139,MIST,detail=True)
    for y in [1216.1,1595.08]:
        for i,(xx,u) in enumerate([(118.455,130.218),(134.779,148.629)]):
            d.barrier((xx,y),(u,y),5.63)
            a=180 if y<1400 else 0
            hanging(d,(xx+u)*.5,y+(1 if a else -1),3.39,7.273,.882,'交通换乘','Ground Transportation',a,top=5.234,ico='train')
    for i,(title,en0,y) in enumerate(zip(names,en,PASSAGES)):
        d.zone(bounds(125.25,y,456.5,18.23),title+' · T1 / T2')
        for x0,x1,w in [(-103.,-43.63,7.35),(295.27,353.54,7.35),(-43.63,118.45,9.01),(130.24,134.77,9.01),(148.64,295.28,9.01)]:
            outer=w<8
            h=3.432 if outer else 5.383
            for sign in (-1,1):
                yy=y+sign*w
                if x0==148.64 and ((i<2 and sign==1) or (i>0 and sign==-1)):
                    for lo,hi in ((x0,159.04),(214.65,x1)):rim(d,(lo,yy),(hi,yy),h,3.232,.106,STEEL,True,.461)
                else:rim(d,(x0,yy),(x1,yy),h,3.232,.106,STEEL,not outer,.461)
                p=Frame(x0 if x0>-50 else x1,yy,d.z)
                if x0 in [-43.63,295.27]:rim(d,(x0,y+7.34*sign),(x0,y+9.04*sign),5.81,glass=True)
            g=box(x0,y-w,x1,y+w)
            civic(d,g,h,steps=(7.473,5.867),panels=True,warm=i==1,lampstyle='panel')
        for xx in (-43.655,295.253):
            d.box(xx,y,4.418,.264,14.777,2.106,MIST,kind='panel')
            for side in (-1,1):d.box(xx,y+side*8.118,2.68,.283,1.738,5.398,MIST,block=True)
        for j,(x0,x1) in enumerate([(-99.64,-51.15),(-35.,27.54),(38.251,99.91),(164.86,224.81),(231.131,282.494),(303.18,350.14)]):
            if j==3:continue
            walkway(d,(x0+x1)*.5,y,-90,x1-x0)
        for j,xx in enumerate((-94.,-48.,-29.407,32.14,100.5,156.47,229.,280.334,300.,345.009)):
            h=3.442 if xx<-43 or xx>295.276 else 5.35
            at=2.91 if h<4 else 3.767
            east='2 号航站楼  T2' if xx>=130 else '磁浮  /  地铁   T2'
            west='1 号航站楼  T1' if xx<=130 else '磁浮  /  地铁   T1'
            hanging(d,xx,y,at,7.173,.751,east,'Terminal 2' if xx>130 else 'Railway   Maglev   Terminal 2',-90,top=h,back=(west,'Terminal 1' if xx<130 else 'Railway   Maglev   Terminal 1','air' if xx<130 else 'train','up'),ico='air' if xx>130 else 'train',arrow='up')
            if h>4 and j%2==0:
                for s in (-1,1):
                    d.add('Totem2' if i!=1 else 'Totem0',xx,y+s*6.482,-90,fit=True)
                    potted(d,(xx+1.526,y+s*6.432))
        for s in (-1,1):
            tactile(d,(-102.81,y+s*4.741),(353.38,y+s*4.741))
            # Commercial ends leave a wide sightline along the centre of each pedestrian route.
            for j,x in enumerate((-22.,-5.,11.,47.,63.,79.,174.,190.,206.,242.,259.,276.)):
                if 159.<x<215.:continue
                if (j+i+(s>0))%4==0:
                    poster(d,x,y+s*8.833,2.488,8.344,2.927,0 if s>0 else 180,(i+j)%5)
                elif (j+i)%3==0:
                    waiting(d,x,y+s*7.119,180 if s>0 else 0,cols=3,rows=1,n=2,chance=.438)
                    d.add('Recycle0',x+5.915,y+s*7.174,fit=True)
                elif j%2==0:
                    service(d,x,y+s*6.037,0 if s==1 else 180,10 if i%2 else 13,7.8,2.434,fit=True)
                else:
                    potted(d,(x,y+s*7.16))
                guest(d,d.frame(x+1.724,y+s*5.517,-90 if s>0 else 90),rot=23.)
            auto_paths(d,(-99.,y+3.646*s),(351.,y+3.646*s),51.61)
        for xx in (115.92,151.447):
            other=('1 号航站楼  T1','Terminal 1','air','up') if xx<130 else ('2 号航站楼  T2','Terminal 2','air','up')
            hanging(d,xx,y,3.912,7.739,.948,'磁浮  /  地铁  /  机场联络线','Maglev   Metro   Airport Link',-90 if xx<130 else 90,top=5.361,ico='metro',arrow='left' if (i!=2)==(xx<130) else 'right',back=other)
        hanging(d,132.5,y,4.821,7.119,.909,title,en0,-90,top=5.391,back=True,bg='#134e69')
        d.mark('WZ'+str(i),title,66.758,y+3.181,90,'transit',.58)
        picture(d,27+i,title,(51.616,y-3.486,1.661),(77.71,y+1.689,2.996),82)
    # Ticketing interfaces and public concourse. Fare-gate doors are the end of the airport scene.
    for j,(x,width) in enumerate([(124.345,11.753),(141.696,13.861)]):
        d.zone(bounds(x,1405.,width,379.),'交通中心 · 换乘大厅')
        for y0,y1 in [(1216.,1254.96),(1273.04,1400.53),(1418.65,1544.94),(1563.05,1595.16)]:
            civic(d,box(x-width*.5,y0,x+width*.5,y1),5.417,(5.74,6.629),warm=True,panels=True)
            for k,y in enumerate(np.arange(y0+6.7,y1-3.61,12.58)):
                sx=x+(-1 if j==0 else 1)*width*.265
                sy=y
                if (k+j)%3==0:
                    for v in (-1.222,0.,1.222):d.add('Kiosk3',sx,sy+v,90 if not j else -90,fit=True)
                elif k%3==1:
                    waiting(d,sx,sy,-90 if not j else 90,1,2,n=1,pairing=True,spacing=1.926)
                else:
                    d.add('Totem2',sx,sy,-90 if not j else 90,fit=True)
                    potted(d,(sx,sy+1.472))
                if k%3==0:
                    t='磁悬浮列车' if j==0 else '地铁 2 号线'
                    hanging(d,x,y,3.572,5.411,.832,t,'Maglev' if j==0 else 'Metro Line 2',0,top=5.41,back=(t,'Maglev' if j==0 else 'Metro Line 2','metro','up'),ico='metro',arrow='down')
            auto_paths(d,(x,y0+.314),(x,y1-.57),47.)
        for k,y in enumerate([1282.,1392.,1426.,1536.]):
            u=1 if j==0 else -1
            sx=x+u*(width*.5-3.881)
            service(d,sx,y,-90*u,9 if k!=2 else 10,w=7.738,l=2.934,h=3.473,fit=True)
        for y in [1278.,1540.]:d.add('ATM',x+1.67,y,90,fit=True)
        d.mark('rail'+str(j),'磁浮换乘' if not j else '地铁换乘',x,1383.4,0,'transit',2.14)
    d.mark('Wuzhou','交通中心 · 五洲中路',128.387,1413.841,96.17,'transit',3.67)
    from inside.market import connect
    from inside.landmarks import aircraft_gallery
    connect(d,base)
    aircraft_gallery(d)

