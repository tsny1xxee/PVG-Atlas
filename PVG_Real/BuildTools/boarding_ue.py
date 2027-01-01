"""Match the operational bellows to the scenic exterior along the selected bridge.
Only the old fixed facade, standby tunnel and turntable covering the occupied
path are cut away. Closed gates, the public walk map and other stands stay intact.
This is purely a render detail, separate from the metric collision controller.
"""
def bridge_style(name,kind):
    if name.startswith('Gates/'):return 'Joint_'+kind
    if name.startswith(('T1/','T2/','S1/','S2/')):return 'Terminal_'+kind
    if name.startswith('Inside/') and not name.split('/')[1].endswith('B'):
        if kind in ('WalkPeople','WalkPace','WalkOcean','WalkSky'):return None
        if name.startswith('Inside/Kit/') and any(n in name for n in ('EGate','Stanchion','Ribbon','GatePod')):return None
        if 'Boarding_' in name:return None
        return 'Terminal_'+kind
    return None
def jet_parameter(m,name,x,y):
    return data_node(m,'VectorParameter',x,y,parameter_name=name,default_value=u.LinearColor(0.,0.,0.,0.))
def portal_visibility(m,wp,legacy):
    pins=dict(World=wp,Low=jet_parameter(m,'PVGMin',-2136,-166),High=jet_parameter(m,'PVGMax',-2136,-348))
    for i in range(16):pins['P'+str(i)]=jet_parameter(m,'PVGLine'+str(i),-2136,102+i*185)
    code=r"""
    float3 X=World.yxz*.01;
    if (High.z<.07 || any(X<Low.rgb) || any(X>High.rgb)) return 1.;
    float3 G[16]={"""+','.join('P'+str(i)+'.rgb' for i in range(16))+"""};
    const bool tunnel="""+('true' if legacy else 'false')+""";
    [loop]for (int k=0;k<15;++k) {
        float3 A=G[k], B=G[k+1];
        float2 v=B.xy-A.xy;
        float vv=dot(v,v);
        if (vv<.00001) continue;
        float d=dot(X.xy-A.xy,v)/vv;
        if (k==0&&d<.025) continue;
        d=saturate(d);
        float3 Q=lerp(A,B,d);
        float3 R=X-Q;
        float w=tunnel ? 4.45 : ((k==0) ? lerp(.984,1.672,saturate(d*4.2)) : 1.682);
        float h=tunnel ? 8.96 : 2.682;
        float lo=tunnel ? -8.3 : -.109;
        if(dot(R.xy,R.xy)<w*w && R.z<h && R.z>lo) return 0.;
    }
    return 1.;
    """
    return custom(m,code,pins,-1578,-318,'FLOAT1')
def door_motion(m,wp,uv):
    shift=jet_parameter(m,'PVGSlide',-981,1228)
    gate=jet_parameter(m,'PVGReader',-982,1530)
    code="""
    float3 relative=World.yxz*.01-Gate.xyz;
    float amount=Move.x*(dot(relative.xy,relative.xy)<1.45 && relative.z>-.2 && relative.z<2.47 ? 1.:0.);
    return float3(Axis.yx*amount*105.5,0.);
    """
    output(custom(m,code,dict(Move=shift,Gate=gate,Axis=uv,World=wp),-489,1012),'WORLD_POSITION_OFFSET')
