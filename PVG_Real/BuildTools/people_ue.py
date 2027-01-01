"""PVG passenger shading and animation inside a single instanced draw material."""
def inhabit(m,kind,uv,me,clock,wp):
    runner=kind=='WalkPace'
    phase=data_node(m,'PerInstanceCustomData',-1325,1651,data_index=0,const_default_value=0.) if runner else None
    weight=data_node(m,'PerInstanceCustomData',-1325,1868,data_index=1,const_default_value=0.) if runner else None
    seed=data_node(m,'PerInstanceRandom',-1221,1380)
    local=data_node(m,'PreSkinnedPosition',-1204,1132)
    pins=dict(Tick=clock,Seed=seed,Foot=uv,Meta=me,Vertex=local)
    pins.update(GuestAt=wp,HostPos=jet_parameter(m,'PVGHost',-1594,2095),Greeting=jet_parameter(m,'PVGGesture',-1594,2284))
    intro='float phase=0.,motion=0.,sit=0.;'
    if runner:
        intro='float phase=StepPhase,motion=saturate(Stride),sit=saturate(-Stride);'
        pins.update(StepPhase=phase,Stride=weight)
    code=intro+r"""
    if(Foot.y<-.5 && abs(Foot.x)<1.2)return float3(0.,0.,0.);
    float kind=floor(Foot.x+.5);
    float limb=step(abs(Foot.x),1.4);
    float w=Foot.x,leg=sin(phase)*sign(w);
    float angle=leg*.366*motion;
    float swing=max(0.,cos(phase)*sign(w))*motion;
    float heel=angle-.496*swing;
    float thigh=min(max(Foot.y,0.),.435),shin=max(0.,Foot.y-.435);
    float lift=(1.-cos(angle))*thigh+(1.-cos(heel))*shin;
    float3 delta=float3(sin(angle)*thigh+sin(heel)*shin,0.,lift)*saturate(abs(w))*100.*limb;
    float core=lerp(1.,saturate(1.-Foot.y*1.105),limb)*motion;
    delta+=float3(0.,1.13*sin(phase),.845*(1.+cos(2.*phase)))*core;
    float time0=Tick+Seed*43.7;
    float breath=sin(time0*(1.356+Seed*.32))+.193*sin(time0*2.677);
    float chest=smoothstep(75.,128.,Vertex.z);
    float shift=.69*sin(time0*.977)+.31*sin(time0*1.43);
    delta+=float3(.292*breath,.48*shift*(1.-motion),.269*breath)*chest;
    if(kind>=7. && kind<=9.){
        // Only the free arm is driven by stride. The luggage arm remains with the grip.
        delta.x+=-sin(phase)*Foot.y*13.4*motion;
        delta.z+=abs(Foot.y)*(1.-cos(sin(phase)*.293))*36.*motion;
    }
    float3 here=GuestAt.yxz*.01-HostPos.xyz;
    float focus=float(dot(here.xy,here.xy)<.296 && here.z>-.02 && here.z<1.9);
    float bow=focus*Greeting.y;
    delta.x+=bow*4.68*smoothstep(80.,148.,Vertex.z);
    delta.z-=bow*.53*smoothstep(85.,146.,Vertex.z);
    if(kind>=2.&&kind<=6.){
        float3 p=Vertex-float3(0.,0.,Meta.y*100.);
        float blend=smoothstep(-2.9,4.8,p.z);
        float nod=.024*sin(time0*1.209)*(.618+.38*Seed)+.013*sin(time0*2.194+.09);
        float a=.061*sin(time0*.91+.12)+.034*cos(time0*.716)+.009*sin(time0*2.811);
        a+=focus*Greeting.x;
        nod-=bow*.216;
        float3 turned=float3(p.x*cos(a)-p.y*sin(a),p.y*cos(a)+p.x*sin(a),p.z);
        float3 tilt=float3(turned.x*cos(nod)-p.z*sin(nod),turned.y,p.z*cos(nod)+turned.x*sin(nod));
        delta+=(tilt-p)*blend;
        // Asymmetric blink at an individual interval. The upper rim travels
        // three times as far as the lower, including every eyelash vertex.
        float cycle=2.74+2.685*Seed;
        float f=frac(time0/cycle)*cycle;
        float blink=smoothstep(0.,.074,f)*(1.-smoothstep(.089,.208,f));
        if(kind==2.) {
            float side=abs(Foot.x-2.);
            float2 tc=float2((side-.025)*56.,(Foot.y-1.563)*72.);
            float cheek=exp(-dot(tc,tc))*smoothstep(3.4,8.1,p.x);
            float smile=sin(time0*1.057+.15)+.4*sin(time0*1.889);
            delta.z+=.099*smile*cheek;
            delta.y+=.058*smile*cheek*sign(Foot.x-2.);
        }
        if(kind==3.){delta.z+=Foot.y*90.*blink;delta.x+=.194*blink*min(1.,abs(Foot.y)*247.);}
        if(kind==4.){delta.z-=(Foot.y+.00167)*89.*blink;delta.x-=.179*blink;}
    }
    // The boarding pair use a negative stride when taking a seat.
    // Fold on two joint curves and keep the soles planted under the row.
    if(sit>0.){
        float h=Vertex.z,f=Vertex.x;
        float knee=smoothstep(34.7,53.3,h),hip=smoothstep(80.8,95.6,h);
        float thighX=lerp(48.1+f,(89.-h)*(.98-.09*hip)+f*hip,knee);
        float thighZ=lerp(h,lerp(47.9+.113*(h-55.)+f,h-37.9,hip),knee);
        float X=lerp(f,thighX,limb)-10.4;
        float Z=lerp(h-37.9,thighZ,limb);
        delta+=float3(X-f,0.,Z-h)*sit;
    }
    return delta;
    """
    delta=custom(m,code,pins,-678,1241)
    trans=data_node(m,'Transform',-418,1068,transform_source_type=u.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_LOCAL,transform_type=u.MaterialVectorCoordTransform.TRANSFORM_WORLD)
    connect(delta,trans);output(trans,'WORLD_POSITION_OFFSET')
    props=r"""
    float zone=floor(Metres.x+.5);
    float3 tone=baseColor;
    float edgeDetail=1.-smoothstep(.001,.006,d);
    float2 chart=float2(Metres.x-zone,Metres.y);
    float2 grainUV=chart*515.;
    float pores=(q.n(grainUV)-.5)*.072+(q.n(grainUV*1.93)-.5)*.051;
    float nv=abs(dot(normalize(View),normalize(Normal)));
    float scatter=0.;
    if(zone==4.){
        // The sclera is an open almond bounded by the inner and outer canthi.
        // Fine iris fibres live under a separate dark limbal ring and two highlights.
        float t=Seconds+Ticket*39.48;
        float2 gaze=.50*float2(tanh(3.*sin(t*1.033)),.49*sin(t*1.17))+.21*float2(sin(2.38*t),cos(2.673*t));
        float2 pos=chart*1000.-gaze;
        float radius=length(pos);
        float an=atan2(pos.y,pos.x);
        float fibre=.165*sin(an*83.+1.5*sin(an*13.)+radius*.48)+.114*sin(an*127.+radius*1.317);
        // Preserve the pupil when the cornea is just a few pixels across.
        // A catchlight cannot spread across the entire iris with distance.
        float spread=fwidth(radius);
        float aa=clamp(spread*.47,.127,1.04);
        float resolved=1.-smoothstep(.81,3.48,spread);
        float3 white=lerp(float3(.394,.353,.316),float3(.319,.216,.187),smoothstep(7.86,16.7,abs(pos.x)));
        float3 iris=tone*(.826+.617*smoothstep(1.91,4.73,radius)+fibre)*float3(1.11,1.13,1.155);
        iris*=1.-.78*smoothstep(4.754,6.21,radius);
        iris=lerp(float3(.0032,.0026,.0031),iris,smoothstep(2.56-aa,2.56+aa,radius));
        float ring=6.38-.34*resolved;
        baseColor=lerp(iris,white*(.658+.342*resolved),smoothstep(ring-aa,ring+aa,radius));
        baseColor*=1.-.42*smoothstep(.18,5.75,pos.y);
        float2 g=(pos-float2(-1.79,1.991))*float2(.898,1.214);
        float wet=1.-smoothstep(.26,.867+aa*.52,length(g));
        wet+=.629*(1.-smoothstep(.169,.548+aa*.312,length(pos-float2(1.973,-1.627))));
        float bloom=exp(-.196*dot(g,g));
        baseColor+=float3(1.,1.06,1.117)*(wet*(.062+resolved*.472)+bloom*(.016+.039*resolved));
        mult=1.;
    }else if(zone==2.||zone==3.||zone==7.){
        float2 flat=World.yz*.01;
        mult+=edgeDetail*(zone==2.?pores:.046*(q.n(flat*731.)-.5));
        if(zone==2.){
            float x=abs(chart.x),z=chart.y;
            float cheeks=exp(-pow((x-.049)*52.,2.)-pow((z-1.605)*56.,2.));
            float spot=smoothstep(.804,.96,q.n(grainUV*.83))*cheeks;
            mult-=spot*.238*edgeDetail;
            baseColor*=1.+float3(.014,-.017,-.022)*cheeks;
            float lip=exp(-pow(x/.018,2.)-pow((z-1.558)/.0034,2.));
            baseColor+=float3(.094,.051,.048)*lip*edgeDetail;
            float grainSkin=q.n(chart*82.)-.5;
            float stubble=saturate((Emission.x-.014)*17.5);
            mult*=1.-stubble*edgeDetail*.76*smoothstep(.46,.87,q.n(chart*831.+q.n(chart*221.)));
            baseColor+=float3(.023,.014,.01)*grainSkin*edgeDetail;
        }
        scatter=.166*pow(1.-nv,2.);
    }else if(zone==6.||zone==5.){
        float2 path=chart*float2(731.,71.);
        float fibre=(q.n(path+q.n(chart*31.)*3.)-.5);
        baseColor*=1.+fibre*.395*edgeDetail;
        baseColor+=float3(.016,.012,.012)*pow(1.-nv,3.);
    }else{
        if((zone==8.||zone==9.)&&chart.x>.079){
            float3 dye=cos(Ticket*13.91+float3(0.,2.094,4.189));
            float amount=1.-.74*smoothstep(.28,.71,max(baseColor.x,max(baseColor.y,baseColor.z)));
            baseColor*=float3(1.,1.,1.)*(.855+.24*Ticket)+dye*(.213*amount);
        }
        float2 pattern=World.yz*.01;
        float weave=(q.n(pattern*438.)-.5)+.382*sin(pattern.x*1771.)*sin(pattern.y*1603.);
        mult+=.116*weave*edgeDetail;
    }
    """
    energy=r"""
    float3 lamp=baseColor*mult;
    float3 tintSkin=lerp(float3(1.,1.,1.),float3(1.08,.824,.728),.39);
    float3 bounce=lamp*(.193+.097*max(0.,N.z))*(1.-.51*Night);
    if(zone==2.||zone==3.||zone==7.)bounce+=lamp*(scatter+.065)*tintSkin;
    if(zone==4.)bounce+=lamp*.127;
    if(zone==6.)bounce+=lamp*.087;
    return bounce;
    """
    return props,energy,seed
