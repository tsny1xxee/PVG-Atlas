"""Movable four-car assemblies, paired doors and passenger-view tunnel scenery."""
from inside.core import *
from inside.metro import LOW,COLOUR,GLOW
from inside.board import INK,YEL
import copy

def track_name(side):return 'L' if side<0 else 'R'
def rider(d,f,kind):
    # Keep seated people as instanced meshes under the same movable group as the coach.
    for key,obj in ASSETS[kind].items.items():
        name='Inside/'+d.id+'/'+d.parts+kind+'_'+key
        if name not in S.meshes:
            m=S.prefab(name,obj.kind,obj.d,obj.shadow)
            m.packs,m.pts,m.cols=copy.deepcopy((obj.packs,obj.pts,obj.cols))
        S.place(name,f.x,f.y,f.z,-f.a)
def pane(g,f,u,v,z,w,h):
    g.quad(*[f.pt(u+du,v,z+dh) for du,dh in [(-w/2,-h/2),(w/2,-h/2),(w/2,h/2),(-w/2,h/2)]],GLAZE)
def window(m,g,f,u,w):
    # Clear opening rather than an opaque, simulated reflection.
    inner=w-.263
    for sign in [-1,1]:
        f.box(m,u+(w-.1315)*.5*sign,0,1.365,.1315,.129,.929,GRAPH)
        f.box(m,u,0,1.365+sign*.411,inner,.136,.116,GRAPH)
        f.box(m,u,-.058,1.365+sign*.351,inner,.043,.023,STEEL)
    pane(g,f,u,-.027,1.365,inner+.017,.745)
def leaf(d,side,u,sg,track,flank,col):
    # Near leaves stow in the door pockets. Offsets are in site Y, not local U.
    move=flank<0
    axis=1 if side.r[1]*sg>0 else -1
    group=('APMDoor'+track+('P' if axis>0 else 'M')) if move else d.parts
    m=d.use('m',group);g=d.use('glass',group)
    center=u+sg*(.429+(.892 if move else 0.))
    q=side.shift(center,.14 if move else 0.)
    q.box(m,0,0,.465,.853,.086,.93,MIST)
    q.box(m,0,0,1.948,.853,.086,.271,MIST)
    q.box(m,0,-.054,.815,.851,.026,.071,col)
    q.box(m,0,-.058,.236,.777,.035,.201,STEEL)
    q.box(m,-sg*.405,-.047,1.023,.041,.092,2.038,RUBBER)
    for sign in (-1,1):
        q.box(m,.365*sign,0,1.371,.121,.094,.902,GRAPH)
        q.box(m,0,-.01,1.371+.413*sign,.761,.109,.084,GRAPH)
    pane(g,q,0,0,1.372,.655,.796)
    q.box(m,-sg*.106,-.071,.916,.083,.057,.023,GOLD)
    if not move and sg==-1:side.sign(d,u,-.091,.719,1.253,.125,'请勿倚靠   Do not lean on doors',style='single',bg='#763e35',px=49)
def screen(d,f,track,tint):
    for k in [-1,1]:
        axis=k*f.r[1]
        group='APMGate'+track+('P' if axis>0 else 'M')
        m=d.use('m',group);g=d.use('glass',group)
        p=f.shift(k*1.321,-.053)
        p.box(m,0,0,.091,.859,.073,.182,ALU)
        p.box(m,0,0,2.036,.86,.082,.105,GRAPH)
        p.box(m,0,0,1.081,.861,.079,.075,tint)
        for sg in (-1,1):p.box(m,sg*.413,0,1.055,.033,.079,2.09,GRAPH)
        pane(g,p,0,0,1.073,.824,1.873)
ALU=mat('929faa',.35,.59)
def tracks(st,ss):
    # An intentionally simplified, fully enclosed passenger-view set. Four sight lines
    # follow the exact same easing function in the mesh and in the player controller.
    x1,y1=st.center;x2,y2=ss.center;total=y1-y2
    curve=lambda p: p*p*(3.-2.*p)
    def line(y):return x1+(x2-x1)*curve(max(0.,min(1.,(y1-y)/total)))
    for side in (-1,1):
        group='Shuttle'+st.city[-1]+track_name(side)
        shade=mat('243038',.797,.18,.032)
        shade2=mat('42525d',.671,.22,.038)
        trim=mat('71808a',.493,.49,.074)
        tone=COLOUR[st.city[-1]]
        warm=mat('ffcf80',.398,.2,1.31)
        glow=mat('97c9e1',.481,.2,1.81)
        # A track is visible under the passing train. The rest of the set is shaped
        # for the view through the side glazing, including occasional identification panels.
        off=13.509*side
        lo=y2+48.34;hi=y1-48.34
        edges=np.linspace(lo,hi,ceil((hi-lo)/52.)+1)
        for i,(start,end) in enumerate(zip(edges,edges[1:])):
            key=group+('%02d'%(i//5))
            solid=st.use('m',key);lamp=st.use('lamp',key)
            mid=.5*(start+end)
            x=line(mid)+off
            drift=line(end)-line(start)
            l=hypot(end-start,drift)+.095
            f=Frame(x,mid,LOW,-degrees(atan2(drift,end-start)))
            # Inner face, roof, bevels and a track bed occlude exterior scenery.
            f.box(solid,0,0,-1.085,6.47,l,.37,shade)
            f.box(solid,0,0,3.341,6.47,l,.298,shade2)
            for flank in [-1.,1.]:
                f.box(solid,flank*3.112,0,1.128,.238,l,4.415,shade)
                f.box(solid,flank*2.956,0,.251,.187,l,.677,shade2)
                f.box(solid,flank*2.918,0,1.881,.134,l,.134,trim)
                f.box(solid,flank*2.918,0,1.709,.134,l,.084,tone)
                f.box(solid,flank*2.945,0,2.756,.352,l,.782,shade2)
                f.box(solid,flank*.718,0,-.681,.121,l,.248,trim)
                f.box(solid,flank*.718,0,-.546,.203,l,.061,STEEL)
            for n,v in enumerate(np.arange(0.,l,3.45)-l*.5):
                f.box(solid,0,v,-.847,2.224,.286,.146,shade2)
                for flank in [-1.,1.]:
                    f.box(solid,flank*2.886,v,1.59,.159,.175,3.2,shade2)
                    if n%3==1:
                        # Warm/cool alternation and broken bands give passing depth through actual glass.
                        f.box(solid,flank*2.811,v,1.402,.14,2.61,.239,GRAPH)
                        f.box(lamp,flank*2.718,v,1.399,.047,2.202,.11,glow if (i+int(flank))%5 else warm)
                    if n%4==3:
                        f.box(lamp,flank*2.809,v,.736,.124,.39,.12,warm)
                if n==6:
                    for flank in (-1,1):
                        p=f.shift(flank*2.824,v,a=-90*flank)
                        p.box(solid,0,0,1.326,6.445,.124,.872,tone)
                        p.box(lamp,0,-.081,1.332,5.979,.042,.091,glow)
            for v in (l*.5,-l*.5):
                f.box(solid,0,v,3.113,5.921,.353,.247,shade2)
        for station in [st,ss]:
            x,y=station.center
            f=station.frame(x+off,y)
            road=station.use('m','PlatformRail')
            for k in [-1,1]:f.box(road,k*.718,0,-.588,.198,96.918,.274,trim)
            # Lit route panels outside the far windows at each station.
            for n in range(4):
                p=station.frame(x+side*15.174,y+(-36+24*n),-90.*side)
                p.box(road,0,0,1.363,23.77,.055,1.86,STEEL)
                p.box(road,0,-.03,1.383,23.772,.052,.949,tone)
                for z in [.802,1.921]:p.box(station.use('lamp','Gallery'),0,-.089,z,23.554,.051,.024,glow)
                for shift in [-7.,0.,7.]:
                    p.sign(station,shift,-.073,1.39,4.249,.677,station.city+'   浦东国际机场','PUDONG AIRPORT',px=123,bg=INK)

# The existing road underpass dips more than six metres below the site datum.
# Ease the set and the rolling stock under it, keeping all four B1 platforms level.
def alignment(t):
    r=np.clip((np.minimum(t,1.-t)-.06)/.26,0.,1.)
    return -4.50*r*r*(3.-2.*r)
def bend_tube(mesh,vertices):
    city=mesh.name.split('/')[1]
    a=FLOORS[city].center[1]
    b=FLOORS['S'+city[1:]].center[1]
    t=(vertices[:,1].astype(float)-a)/(b-a)
    vertices[:,2]+=alignment(t)
    deriv=(alignment(t+.00001)-alignment(t-.00001))/(.00002*(b-a))
    vertices[:,4]-=vertices[:,5]*deriv
    vertices[:,3:6]/=np.maximum(1.e-6,np.linalg.norm(vertices[:,3:6],axis=1)[:,None])
