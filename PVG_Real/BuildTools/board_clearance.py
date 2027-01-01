"""Verify activated boarding routes against the submitted models.

Onboard/JetNNN and ViewNNN replace the standby facade only for that gate.
Verify the central 36 cm wide sight/body lane through every active assembly
and the cabin centre aisles, including passengers and handrails. Use exact
triangle vs sheared box checks, independent of the walking controller.
"""
import numpy as np
import shapely as sh
from collections import defaultdict,Counter
from metro_proof import ROOT,MODEL,QA,read,digest,mesh_data,crossing
from boarding_ue import bridge_style
import json,math,re,sys

DATA=ROOT/'PVGAtlas/Content/PassengerData/PVG_Boarding.json'
def run():
    flight=read(DATA)
    names=[];owners=[];areas=[];centres=[];axes=[];sizes=[];bounds=[]
    def lane(name,owner,area,a,b,w,bottom,top):
        a,b=np.asarray(a[:3]),np.asarray(b[:3])
        vec=b-a;L=np.linalg.norm(vec[:2]);x,y=vec[:2]/L
        basis=np.array([[x,y,0.],[-y,x,0.],[-vec[2]*x/L,-vec[2]*y/L,1.]])
        names.append(name);owners.append(owner);areas.append(area)
        centres.append((a+b)*.5+[0.,0.,(bottom+top)*.5])
        sizes.append(np.array([L*.5,w,(top-bottom)*.5]))
        axes.append(basis.T)
        bounds.append([np.minimum(a,b)+[-w,-w,bottom],np.maximum(a,b)+[w,w,top]])
    tested=set()
    for idx,r in enumerate(flight['paths']):
        pts=r['nodes'];key=r['key'];c=flight['cabins'][r['stand']];t=flight['types'][c['type']]
        for i,(a,b) in enumerate(zip(pts,pts[1:])):
            lane(key+'/'+str(i),idx,'reader' if i==0 else 'link',a,b,.18,.20,1.831)
        def world(x,s):
            th=math.radians(c['yaw']);u,v=math.cos(th),math.sin(th)
            return [c['nose'][0]+x*u-s*v,c['nose'][1]-x*v-s*u,c['sill']]
        left=t['aisles'][0];right=t['aisles'][-1]
        ss=[s[0] for s in t['cross']]
        lane(key+'/L1',idx,'link',pts[-1],world(left,ss[0]),.18,.176,1.818)
        if r['stand'] in tested:continue
        tested.add(r['stand'])
        for j,x in enumerate(t['aisles']):
            lane(key+'/aisle'+str(j),idx,'cabin',world(x,ss[0]),world(x,ss[-1]),.114,.175,1.795)
        for j,s in enumerate(ss):
            end=t['crossLimit']
            start=left if not j else -end
            finish=(right+.182 if right else .311) if not j else end
            lane(key+'/cross'+str(j),idx,'cabin',world(start,s),world(finish,s),.125,.163,1.772)
    bounds=np.asarray(bounds);areas=np.array(areas);owners=np.asarray(owners)
    tree=sh.STRtree(sh.box(bounds[:,0,0],bounds[:,0,1],bounds[:,1,0],bounds[:,1,1]))
    hits=Counter();stats=Counter()
    def compare(rec,xyz,tri,ids):
        if not len(ids):return
        name=rec['name'];cover=bridge_style(name,rec['material'])
        # The facade and static tunnel use runtime 3D cutouts along this path.
        # These start 9 cm beyond the gate and never hide the gate furniture.
        if cover:
            ids=ids[areas[ids]!='link']
            if not len(ids):return
        # Other operating bridges are not present in this gate state.
        if name.startswith(('Onboard/Jet','Onboard/View')):
            ids=ids[owners[ids]==int(name[-3:])]
            if not len(ids):return
        pts=xyz[tri];lo=pts.min(1);hi=pts.max(1)
        for k in ids:
            stats['mesh_segments']+=1
            keep=(hi>bounds[k,0]).all(1)&(lo<bounds[k,1]).all(1)
            if not keep.any():continue
            local=(pts[keep]-centres[k])@axes[k]
            stats['box_candidates']+=len(local)
            bad=crossing(local,sizes[k])
            if bad:hits[names[k]+' '+name]+=bad
    for file in sorted(MODEL.glob('*.json')):
        if file.stem.startswith('_') or file.stem=='Calibration':continue
        for m in read(file)['meshes']:
            name=m['name']
            if name.startswith(('Atmosphere/','Luminaire/')):continue
            if m['prefab']:
                if not m['placements']:continue
                loc=np.array(m['placements'])
                low,high=np.array(m['bbox'])
                k=np.deg2rad(loc[:,3]);u=np.cos(k);v=np.sin(k)
                offset=loc[:,4:]*(low+high)*.5
                bb=loc[:,4:]*(high-low)*.5
                centre=loc[:,:3]+np.column_stack((offset[:,0]*u+offset[:,1]*v,offset[:,1]*u-offset[:,0]*v,offset[:,2]))
                rad=np.column_stack((bb[:,0]*abs(u)+bb[:,1]*abs(v),bb[:,1]*abs(u)+bb[:,0]*abs(v),bb[:,2]))+.004
                low=centre-rad;high=centre+rad
                ii,jj=tree.query(sh.box(low[:,0],low[:,1],high[:,0],high[:,1]))
                take=(high[ii,2]>bounds[jj,0,2])&(low[ii,2]<bounds[jj,1,2])
                if not take.any():continue
                pairs=defaultdict(list)
                for a,b in zip(ii[take],jj[take]):pairs[a].append(b)
                raw,tr=mesh_data(m)
                for i,js in pairs.items():
                    base=raw*loc[i,4:]
                    xyz=base@np.array([[u[i],-v[i],0.],[v[i],u[i],0.],[0.,0.,1.]])+loc[i,:3]
                    compare(m,xyz,tr,np.array(js))
            else:
                lo,hi=m['bbox']
                ids=tree.query(sh.box(*lo[:2],*hi[:2]))
                ids=ids[(bounds[ids,0,2]<hi[2])&(bounds[ids,1,2]>lo[2])]
                if not len(ids):continue
                v,t=mesh_data(m)
                xyz=v+np.array(m['at'])
                if name.startswith('Onboard/Readers'):
                    # Apply the exact vertex shift of the active pair of leaves.
                    path=MODEL/'Geometry'/(name+'.pvg')
                    axis=np.frombuffer(path.read_bytes(),'<f4',len(v)*14,offset=12).reshape(-1,14)[:,6:8]
                    for k in ids:
                        p=flight['paths'][owners[k]]['nodes'][1][:3]
                        delta=xyz-p
                        move=np.sum(delta[:,:2]**2,axis=1)<1.45
                        move&=(delta[:,2]>-.2)&(delta[:,2]<2.47)
                        shifted=xyz.copy();shifted[move,:2]+=axis[move]*1.055
                        compare(m,shifted,t,np.array([k]))
                else:compare(m,xyz,t,ids)
    record=dict(paths=len(flight['paths']),stands=len(tested),segments=len(names),counts=stats,
                overlaps=hits,sha256=digest(DATA))
    (QA/'BoardClearance.json').write_text(json.dumps(record,indent=2),'utf8')
    print('Active passage checks',len(names),stats,'issues',len(hits),hits.most_common(16))
    assert not hits
if __name__=='__main__':run()
