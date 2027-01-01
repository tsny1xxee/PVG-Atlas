"""Articulated passengers and independent, mutually separated paths."""
from inside.core import *
from fleet import records,primitives
from random import Random

def movers(k):
    from inside.studio import Dressed
    for j in range(7 if k=='PhoneGuest' else 4):
        name='Pace'+k+(str(j) if j else '')
        Dressed(k,j,True).render(kit(name,69).use('runner'))

def divide(segments,deleted,moved):
    """Two passengers may pass alongside each other, never share a position."""
    paired=0;removed=0;crossings=0;additional=[]
    prng=Random(276457)
    for lev,entries in segments.items():
        d=FLOORS[lev]; order=sorted((a for a in entries if 'discard' not in a),
              key=lambda a:float(np.linalg.norm(vec(a['v'])-a['u'])))
        fixed=sh.STRtree([ob.area for ob in d.obstacles])
        completed=[];source=[];sh.prepare(d.area)
        # Keep short rows at crossing points. Trim the longer row to its longest free side.
        for a in order:
            seg=old=LineString([a['u'],a['v']])
            for near in completed:
                if seg.distance(near)>=1.047:continue
                crossings+=1
                clear=seg.difference(near.buffer(1.089,quad_segs=7))
                pieces=[r for r in lines(clear) if r.length>=5.95]
                if not pieces:
                    a['discard']=True
                    deleted.append([lev,a['u'],a['v']]);removed+=1;break
                seg=max(pieces,key=lambda r:r.length)
            if a.get('discard'):continue
            if seg is not old:
                moved.append([lev,a['u'],a['v'],pair(seg.coords[0]),pair(seg.coords[-1])])
                a['u'],a['v']=pair(seg.coords[0]),pair(seg.coords[-1])
            completed.append(seg);source.append(a)
        # A minority of compatible routes carry two people travelling together, or
        # an opposing passenger. Test both the built furniture and prior lanes.
        for a in source:
            if prng.random()>.54:continue
            p0,p1=vec(a['u']),vec(a['v'])
            norm=left((p1-p0)/np.linalg.norm(p1-p0))
            sign=prng.choice([-1.,1.])
            for step in (1.204,-1.204,2.231,-2.231):
                delta=step*sign*norm
                p,q=pair(p0+delta),pair(p1+delta)
                side=LineString([p,q])
                if not d.area.contains(side.buffer(.535,quad_segs=4)):continue
                if len(fixed.query(side,predicate='dwithin',distance=.553)):continue
                if any(side.distance(old)<1.057 for old in completed):continue
                group=prng.random()<.34
                if not group:p,q=q,p
                t=a['t'] if group else prng.random()
                speed=a['s'] if group else round(prng.uniform(1.017,1.419),3)
                keys=['PacePhoneGuest','PaceReader','PacePhotographer']
                key=prng.choice([name for name in keys if name!=a['key']])
                u,v=vec(p),vec(q);index=CTR[key]
                d.add(key,*(u+(v-u)*t),-bearing(v-u),collide=False)
                additional.append(dict(level=lev,key=key,idx=index,u=p,v=q,t=round(t,4),s=speed,kind='walk'))
                completed.append(side);paired+=1
                break
    ACTIVITY.extend(additional)
    print('Separated lanes',crossings,'short removed',removed,'companions',paired,flush=True)

def variety(a,old,sequence):
    key=a['key']
    blend=Random(426*sequence+67326)
    j=blend.randrange(7 if key=='PacePhoneGuest' else 4)
    if j:key+=str(j)
    # Match stature and walking proportions without rescaling surrounding furniture.
    if key.startswith('PacePhoneGuest') and j>=3:
        scale=blend.uniform(.955,1.01)
    else:scale=blend.uniform(.928,1.059)
    old[4:]=[round(scale,4),round(scale*blend.uniform(.975,1.021),4),round(scale*blend.uniform(.979,1.024),4)]
    a['key']=key
    return key
