"""Parametric public entrance, graded link and telescoping boarding corridor.
Every point, floor sample, handrail, light and swing joint uses one station line.
"""
from cabin import *
from inside.airside import occupied
from inside import schedule,board
from fleet import xy
def doc(path):return json.loads(path.read_bytes())
def dot(a,b):return float(np.dot(a,b))
def mag(a):return float(np.linalg.norm(a))
def lin(a,b,t):return (1-t)*a+t*b
def vn(d):return np.array([d[1],-d[0]])
def reader(scene,gate):
    # Vertex motion moves both leaves in opposite directions in their own
    # coordinate systems. A reader 5 km away never reacts to this gate.
    m=scene.mesh('Onboard/Readers','WalkReader',122,False)
    for sign in (-1,1):
        g=gate.shift(1.062,0)
        tmp=Mesh(None,'Leaf','',0,False,False)
        u=sign*.506
        g.box(tmp,u,-.11,1.151,1.011,.133,2.302,mat('bad0d5',.316,.517))
        g.box(tmp,u,-.183,1.118,.927,.029,2.148,FOAM)
        g.box(tmp,u,-.201,.169,.891,.018,.241,TITAN)
        g.box(tmp,u,-.202,1.549,.698,.018,.569,BASE)
        g.box(tmp,u,-.215,1.549,.634,.017,.511,mat('284050',.178,.337,.021))
        g.box(tmp,sign*.022,-.206,1.153,.027,.043,2.279,RUBBER)
        for h in (.819,.884):g.box(tmp,u,-.204,h,.955,.017,.026,TEAL)
        g.box(tmp,u,-.211,1.068,.817,.035,.161,MOSS)
        letters(tmp,'BOARDING' if sign==1 else 'PVG',g.pt(u,-.234,1.064),(*g.r*(.599 if sign==1 else .244),0),(0,0,.078),SIGN)
        for d in (-1,1):
            g.box(tmp,u+d*.393,-.204,1.911,.041,.014,.028,MOSS)
        # A local pack target keeps the attributes metric until the final scene split.
        data=[]
        tmp.write=lambda p,t,suffix:data.append((p,t))
        tmp.pack()
        for p,t in data:m.explicit(p[:,:3],p[:,3:6],np.tile(g.r*sign,(len(p),1)),p[:,8:],t)

def trace(g,b,small):
    axis=g.f;first=g.xy(1.062,0)
    z=g.z
    pivot=np.array(b['pivot'])
    right=xy(b['heading'])[0];door=np.array(b['door'])
    end=door-right*1.91
    h0=5.25 if b['site']=='T1' else 5.59
    h1=b['at'][2]+profiles[records[b['aircraft']]['type']]['sill']
    approach=first-axis*(4.915 if small else 5.627)
    lead=first+axis*3.63
    points=[];stair=[]
    def add(p,h,w,stage=1,steps=0):
        points.append((p,float(h),float(w),stage));stair.append(int(steps))
    add(approach,z,.223,0)
    add(first,z,.749,0)
    add(lead,z,1.402,1)
    d=norm2(pivot-lead)
    if dot(d,axis)<-.13:
        # Doors in a recessed end lounge turn back along an airside corridor.
        turn=vn(axis)*np.sign(dot(vn(axis),d))
        # H181 & H182 face east on the ground floor of the north pier.
        # Run all the way round its north end before heading west to the
        # parking stand. An earlier turn cuts back through the departure room.
        run=(50.24-lead[1])/turn[1] if b['ref'] in ('181','182') else 11.13
        assert run>3.0
        lead=lead+turn*run
        add(lead,z,1.402)
    length=mag(pivot-lead)
    d=norm2(pivot-lead)
    delta=h0-z
    q0=lead+d*2.206
    add(q0,z,1.402)
    rest=2.645 if dot(d,norm2(end-pivot))>0 else 3.198
    q1=pivot-d*rest
    if abs(delta)>2.04:
        # Two real stair flights with a level intermediate landing. Their walk
        # surface is a continuous stringer, so the camera never rattles on steps.
        n=math.ceil(abs(delta)/.167)
        tread=min(.352,(mag(q1-q0)-1.65)/n)
        n1=n//2
        assert tread>.249,(b['ref'],tread,length,delta)
        extra=mag(q1-q0)-tread*n-1.57
        start=q0+d*extra*.5
        if extra>.17:add(start,z,1.402)
        else:start=q0
        mid=start+d*n1*tread
        add(mid,z+delta*n1/n,1.402,1,n1)
        add(mid+d*1.57,z+delta*n1/n,1.402)
        second=mid+d*(1.57+(n-n1)*tread)
        add(second,h0,1.402,1,n-n1)
        if mag(second-q1)>.059:add(q1,h0,1.402)
    else:add(q1,h0,1.402)
    add(pivot,h0,1.273,2)
    arm=norm2(end-pivot)
    add(pivot+arm*2.653,h0,1.202,2)
    add(end-arm*1.238,h1,1.117,2)
    add(end,h1,1.047,3)
    add(door,h1,.536,3)
    return points,stair
def steel(m,a,b,w,h,c):
    # Vertical-plane ribbon with fixed world height. Long slopes retain their thickness.
    d=norm2(np.array(b[:2])-a[:2]);r=vn(d)*w*.5
    ps=[(p[0]+s*r[0],p[1]+s*r[1],p[2]-.5*h) for p,s in [(a,-1),(a,1),(b,1),(b,-1)]]
    m.cuboid(ps,[(x,y,z+h) for x,y,z in ps],c)
def spans(points):
    ds=[norm2(b[0]-a[0]) for a,b in zip(points,points[1:])]
    sides=[vn(d) for d in ds]
    ax=[sides[0]]
    for i,j in zip(sides,sides[1:]):
        d=norm2(i+j);ax.append(d/max(.32,dot(d,i)))
    return ds,[*ax,sides[-1]]
def route(scene,number,key,b,g,small):
    pp,stairs=trace(g,b,small)
    ident='%03d'%number
    m=scene.mesh('Onboard/Jet'+ident,'WalkBoardBridge',0,True)
    glas=scene.mesh('Onboard/View'+ident,'WalkGlass',0,False)
    lamps=[];nodes=[];masks=[]
    ds,ax=spans(pp)
    z0=g.z
    for j,(p,h,w,stage) in enumerate(pp):
        nodes.append([*pair(p),round(h,5),round(max(.205,w-.31) if j else w,4),stage])
    # The operating corridor is a fitted replacement for the corresponding
    # scenic facade panels only inside this local swept volume.
    for j in range(1,len(pp)):
        p,h,w,stage=pp[j];masks.append([*pair(p),round(h,5)])
    assert len(masks)<=16
    for i in range(1,len(pp)-1):
        p,h,w,stage=pp[i];q,z,v,nextstage=pp[i+1];step=stairs[i+1]
        d=ds[i];r=vn(d);L=mag(q-p);a0=ax[i];a1=ax[i+1]
        end=i==len(pp)-2
        arm=stage>=2
        top=2.363 if arm else 2.608
        top0=2.286 if i==1 else top
        top1=2.014 if end else 2.363 if nextstage==2 else top
        def at(t,x=0,dz=0,ceil=False):
            pos=lin(p,q,t)+x*lin(a0*w,a1*v,t)
            return join(pos,lin(h,z,t)+dz+(lin(top0,top1,t) if ceil else 0.))
        def wall(a,bb,xx,low,high,col,part=m,ceil=False):
            part.quad(at(a,xx,low,ceil),at(bb,xx,low,ceil),at(bb,xx,high,ceil),at(a,xx,high,ceil),col)
        def panel(a,bb,x0,x1,dz,col,ceil=False):
            m.quad(at(a,x0,dz,ceil),at(a,x1,dz,ceil),at(bb,x1,dz,ceil),at(bb,x0,dz,ceil),col)
        def edge(x,y,wd,ht,c,ceil=False):
            steel(m,at(0,x,y,ceil),at(1,x,y,ceil),wd,ht,c)
        if step:
            for k in range(step):
                a=k/step;end0=(k+1)/step
                rise=(z-h)/step
                low=.0 if rise>0 else rise
                high=low-rise
                m.quad(at(a,-1,low),at(a,1,low),at(end0,1,high),at(end0,-1,high),tint(FELT,1.21 if k%2 else 1.033))
                t=end0 if rise>0 else a
                m.quad(at(t,-1,0),at(t,1,0),at(t,1,-abs(rise)),at(t,-1,-abs(rise)),EDGE)
                s0=lin(a,end0,.827) if rise<0 else a
                s1=lin(a,end0,.173) if rise>0 else end0
                hh=lambda t:low-rise*(t-a)*step+.003
                m.quad(at(s0,-.932,hh(s0)),at(s0,.932,hh(s0)),at(s1,.932,hh(s1)),at(s1,-.932,hh(s1)),GOLD)
        else:
            panel(0,1,-1.,1.,0.,(mat('596977',.823,.045) if not arm else mat('435768',.807,.026)) if not end else EDGE)
            for sign in (-1,1):
                panel(0,1,.81*sign,.835*sign,.0045,GOLD if arm else mat('6ed2dd',.486,.147,.221))
                panel(0,1,.863*sign,.873*sign,.0048,CLOUD)
            for k in range(1,round(L/1.419)+1):
                a=(k-.587)*1.419/L
                if .079<a<.947:panel(a,a+.015/L,-1,1,.004,BASE)
        panel(0,1,-1.04,1.04,-.291,STEEL)
        panel(0,1,-1.04,1.04,0,FOAM,True)
        panel(0,1,-1.04,1.04,.221,STEEL,True)
        for s in (-1,1):
            edge(.998*s,-.134,.165,.322,EDGE)
            edge(.992*s,.109,.166,.241,WALL,True)
            edge(.487*s,-.018,.124,.036,BASE,True)
            edge(.487*s,-.043,.079,.016,GLOW if not arm else ICE,True)
            edge(.91*s,1.001,.053,.047,TITAN)
            edge(.902*s,1.039,.039,.029,mat('84684c',.397,.093))
            if i==1 or end or i==len(pp)-3 or (i==2 and L<3):
                # Flexible bellows and fire-rated airside vestibule.
                cc=mat('3a4853',.658,.138) if arm else WALL
                m.quad(at(0,s,-.04),at(1,s,-.04),at(1,s,.031,True),at(0,s,.031,True),cc)
            else:
                wall(0,1,s,0,.616,SILK)
                wall(0,1,s,-.278,.075,WALL,ceil=True)
                glas.quad(
                    at(0,s,.591),at(1,s,.591),at(1,s,-.261,True),at(0,s,-.261,True),GLAZE)
                edge(.982*s,.597,.118,.086,STEEL)
                edge(.983*s,.514,.089,.051,SKY)
                edge(.996*s,-.269,.124,.054,STEEL,True)
            edge(.957*s,.105,.114,.18,BASE)
            edge(.941*s,.214,.068,.036,ICE if arm else GLOW)
            n=max(1,round(L/(.162 if end else 1.43 if arm else 1.965)))
            for k in range(n):
                t=k/n
                b0=at(t,s,.123);b1=at(t,s,.002,True)
                m.beam(b0,b1,.094,.083,EDGE if end else SILK)
                m.beam(at(t,s,.927),at(t,.91*s,1.004),.036,.036,CHROME)
                if not k%2:
                    m.beam(at(t,-1.,-.028,True),at(t,1.,-.028,True),.066,.058,STEEL if arm else WALL)
        if L>=3.32:
            n=math.ceil(L/5.)
            for j in range(n):lamps.append([*at((j+.5)/n,0,-.142,True),5.207,1.1])
        if not step and L>5.91:
            for station in np.arange(2.99,L-1.48,5.79):
                k=station/L
                a,b0,c0=[np.array(at(k+q0/L,q1,.009)) for q0,q1 in [(0,0),(-.232,.178),(-.232,-.178)]]
                for t in (b0,c0):m.beam(t,a,.046,.009,mat('92e4e3',.478,.03,.415))
    # Flexible weather boot to the curved L1 surround. Its top follows the hull
    # far enough to close the space above the passenger's head.
    door=np.array(b['door']);right=xy(b['heading'])[0];across=vn(right);sill=pp[-1][1]
    t=profiles[records[b['aircraft']]['type']];radius=t['width']*.5
    def boot(offset,side,rise):return join(door+right*offset+across*side,sill+rise)
    def hull(rise):
        return radius+.047-radius*sqrt(max(.002,1-((rise-.255)/(radius*1.035))**2))
    for si in (-1,1):
        for k in np.linspace(0,1.91,22):
            a=k+1.91/22
            m.quad(boot(0,.536*si,k),boot(hull(k)+.083,.536*si,k),boot(hull(a)+.083,.536*si,a),
                   boot(0,.536*si,a),BORDER)
            m.beam(boot(hull(k)+.046,.526*si,k),boot(hull(a)+.046,.526*si,a),.032,.029,IVORY)
    m.quad(boot(0,-.536,2.014),boot(0,.536,2.014),boot(hull(2.014)+.07,.536,2.005),boot(hull(2.014)+.07,-.536,2.005),EDGE)
    # Double-sided direction boards are high enough to pass beneath.
    for idx,forward,reverse0 in [(2,'BOARDING    '+key,'TERMINAL'),(len(pp)-4,'TO AIRCRAFT','GATE   '+key)]:
        p,h,w,stage=pp[idx];d=ds[idx];r=vn(d);a=atan2(r[1],r[0])
        pos=p+d*.37
        m.box(*pos,h+2.109,1.378,.077,.229,NAVY,a)
        for sign,msg in ((1,forward),(-1,reverse0)):
            letters(m,msg,join(pos-sign*d*.043,h+2.114),(*r*.913*sign,0),(0.,0.,.103),SIGN)
            m.box(*(pos-sign*d*.044+r*sign*.562),h+2.103,.083,.013,.082,MOSS,a)
        for ds0 in (-1,1):m.pole(*(pos+r*ds0*.571),h+2.185,.297,.019,STEEL,6)
    # A lit threshold and a contrasting strip delineate the docking plate.
    m.beam(boot(-.022,.523,.008),boot(-.022,-.523,.008),.077,.019,GOLD)
    return nodes,stairs,masks,np.round(lamps,4).tolist()

def connect(report):
    readers=doc(BUILD/'Readers.json')
    walk=doc(RDATA/'PVG_Walk.json')
    scene=Scene('Jetways');paths=[]
    source=occupied()
    for index,gate in enumerate(readers):
        g=Frame(*gate['center'],gate['angle'])
        for key in gate['keys']:
            no=int(re.sub(r'\D','',key))
            b=source[no]
            n=len(paths)
            spot=next(t for t in walk['spots'] if t['level']==gate['deck'] and t['id'].endswith('_'+key) and t['type']=='gate')
            nodes,steps,masks,lamps=route(scene,n,key,b,g,gate['small'])
            flight,bank,city,tm,state=schedule.depart(key)
            dest,abbr,_=(board.INTL if bank%2 else board.DEST)[city]
            assert abs(report['cabins'][b['ref']]['sill']-nodes[-1][2])<.002
            paths.append(dict(id=spot['id'],shot=spot['shot'],deck=gate['deck'],key=key,door=index,group=gate['group'],
                       flight=flight,city=dest,iata=abbr,time=tm,stand=b['ref'],nodes=nodes,steps=steps,mask=masks,lights=lamps))
            if n%7==6:scene.flush()
    for gate in readers:reader(scene,Frame(*gate['center'],gate['angle']))
    assert {t['stand'] for t in paths}==set(report['cabins'])
    scene.info=dict(readers=len(readers),paths=len(paths),steps=sum(sum(x['steps']) for x in paths))
    scene.save()
    report.update(version=1,paths=paths)
    file_json(RDATA/'PVG_Boarding.json',report)
    print('Boarding-ready',scene.info,flush=True)
