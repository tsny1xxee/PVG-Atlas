"""Proportion, fabric seams and face shading for the project's own passenger library."""
from inside.core import *

HEAD={'Hairline','Face_neck_ears','Brow_hair','Eye_cornea','Iris','Pupil','Wire_frame','Temple','Bridge','Tied_hair','Headset','Cap','Visor'}
def fit(pieces):
    scale=max(p[:,2].max() for nm,p,*_ in pieces if nm=='Torso')/1.463
    out=[]
    for nm,raw,n,uv,col,ix in pieces:
        p=raw.copy()/scale
        if nm in ('Draped_sleeves','Shoulder_cap'):
            x=p[:,0];z=p[:,2].copy()
            t=np.clip((z-1.12)/.315,0.,1.)
            x*=1.-.155*t
            p[:,2]-=np.clip((np.abs(x)-.131)*.35,0.,.045)*t
            if nm=='Shoulder_cap':p[:,2]-=.031
        if nm=='Torso' and len(raw)>60:
            z=p[:,2].copy()
            p[:,2]=np.interp(z,[.9,1.,1.156,1.31,1.463],[.986,1.047,1.156,1.31,1.463])
            p[:,0]*=1.+.166*np.clip((1.155-z)/.197,0,1)
            p[:,1]*=1.+.136*np.clip((1.155-z)/.197,0,1)
            p[:,2]-=np.maximum(0.,abs(p[:,0])-.117)*.261*np.clip((z-1.343)/.064,0,1)
        if nm=='Tailored_trousers':
            trouser=col
            t=np.clip((p[:,2]-.811)/.162,0.,1.)
            p[:,0]*=1.-.101*t
            p[:,1]*=1.-.116*t
        if nm=='Tailoring':
            p[:,1]+=.005
        if nm in ('Eye_cornea','Iris','Pupil'):
            p[:,1]+=.0045
            p[:,2]=1.636+(p[:,2]-1.636)*.912
        if nm=='Face_neck_ears':
            # Smooth the transition at the ears, and preserve clear edges around the eyes.
            p[:,0]*=1.-.069*np.clip((abs(p[:,0])-.085)/.018,0.,1.)
        out.append((nm,p*scale,n,uv,col,ix))
    m=Mesh(None,'Waist','',0,False,False)
    form(m,[(0,0,z*scale,x*scale,y*scale) for z,x,y in [
        (.813,.073,.071),(.874,.16,.093),(.915,.185,.113),
        (.962,.191,.121),(1.003,.185,.111),(1.047,.173,.103)]],trouser,28)
    a,idx=m.packs[0]
    out.append(('Waist',a[:,:3],a[:,3:6],None,trouser,idx))
    return out

def finish(k,nm,p,n,col,j,scale):
    if nm=='Tailoring':
        col=tint(col,.623 if j else .791)
    if nm not in HEAD:return p,n,col
    if nm=='Face_neck_ears':
        x,y,z=(p/scale).T
        mask=np.clip((y-.073)/.043,0.,1.)
        def haze(c,w,t,h):return np.exp(-((np.abs(x)-c)/w)**2-((z-t)/h)**2)
        lip=mask*np.clip(haze(.006,.021,1.564+.004*(abs(x)/.035)**2,.0087),0.,1.)
        brow=mask*haze(.036,.021,1.644,.014)
        blush=mask*haze(.052,.027,1.595,.023)
        cheek=mask*haze(.045,.027,1.62,.016)
        ears=np.clip((np.abs(x)-.086)/.024,0.,1.)
        under=np.clip((1.539-z)*22.,0.,1.)
        c=np.tile(np.asarray(col),(len(p),1))
        c[:,:3]*=(1.-.205*under-.14*ears-.217*brow-.116*cheek)[:,None]
        c[:,:3]*=1.+blush[:,None]*np.array([.079,-.048,-.061])
        c[:,:3]*=1.+lip[:,None]*np.array([-.20,-.626,-.513])
        col=c
    if k not in ('Dispatch','Concierge'):
        angle=radians((-3,4,-11,6,-6,8,-4)[j])
        pitch=radians(-8 if k=='PhoneGuest' else -6 if k=='Reader' else 1.)
        rot=np.array([[cos(angle),sin(angle),0.],[-sin(angle),cos(angle),0.],[0.,0.,1.]])
        rot=rot@np.array([[1.,0.,0.],[0.,cos(pitch),sin(pitch)],[0.,-sin(pitch),cos(pitch)]])
        centre=np.array([0.,0.,scale*1.488])
        weight=np.clip((p[:,2]/scale-1.449)/.081,0.,1.)[:,None]
        p=p+((p-centre)@(rot-np.eye(3)))*weight
        n=n+(n@(rot-np.eye(3)))*weight
        n/=np.maximum(1e-7,np.linalg.norm(n,axis=1,keepdims=True))
    return p,n,col
