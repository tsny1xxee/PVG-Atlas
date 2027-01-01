"""Airframe geometry sanity checks without touching the finished assets."""
from cabin import *
for key,a in records.items():
    if not key.startswith('AC_') or a['type']=='B77F':continue
    cab=Cabin(key);sc=Scene('CabinPreview')
    m=sc.prefab('Liner','WalkPanel',0,True);g=sc.prefab('Clear','WalkGlass',0,False)
    cab.airframe(sc,(m,g))
    shells=sc.meshes['Onboard/Air_'+key].packs
    v=np.concatenate([p for p,ix in shells])
    print(key,len(cab.rows),len(cab.windows),len(v),np.round(v[:,:3].min(axis=0),3),np.round(v[:,:3].max(axis=0),3))
    for name,p,n,uv,col,ix in primitives(key):
        if name in aircraft_trim.OMIT or name=='Cabin_window_frames':continue
        local=cab.L*.5-p[:,1]
        ids=(abs(p[:,0])<cab.R-.085)&(local>cab.front)&(local<cab.aft)&(p[:,2]>cab.Z+.025)
        if ids.any():print(name,np.round(p[ids].min(0),3),np.round(p[ids].max(0),3))
