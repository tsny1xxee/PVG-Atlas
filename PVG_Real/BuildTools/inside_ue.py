"""Executed in bake.py's editor context. All indoor materials share the flight scene exposure."""
def passenger_image(name,linear=False):
    path='/Game/Atlas/Passenger/'+name
    im=out/(name+'.png')
    sig=qa/'Inside'/(name+'.sha256')
    sig.parent.mkdir(exist_ok=True)
    key=hashlib.sha256(im.read_bytes()).hexdigest()
    t=disk(path)
    if not t or not sig.is_file() or sig.read_text('utf8')!=key:
        task=setp(u.AssetImportTask(),filename=str(im),destination_path='/Game/Atlas/Passenger',
            destination_name=name,automated=True,replace_existing=True,save=True)
        tools.import_asset_tasks([task])
        t=disk(path)
        assert t,path
        setp(t,srgb=not linear,never_stream=True,compression_settings=u.TextureCompressionSettings.TC_MASKS if linear else u.TextureCompressionSettings.TC_DEFAULT,
             address_x=u.TextureAddress.TA_CLAMP,address_y=u.TextureAddress.TA_CLAMP)
        assert lib.save_loaded_asset(t,only_if_is_dirty=False)
        sig.write_text(key,'utf8')
    return t

def walk_surface(m,kind,uv,rg,br,me,wp,cam,normal,day,clipper=None):
    def param(s,v,x,y):
        return data_node(m,'ScalarParameter',x,y,parameter_name=s,default_value=v)
    eye=data_node(m,'CameraPositionWS',-1070,870)
    clock=data_node(m,'Time',-1070,1055)
    if kind=='WalkTunnel':
        setp(m,shading_model=u.MaterialShadingModel.MSM_UNLIT,two_sided=True)
        code="""float2 p=World.xz*.01;
        float pulseDist=abs(frac((p.x-Flow*18.5)/14.2)-.5);
        float fade=1.-smoothstep(.014,.073,pulseDist);
        float h=abs(p.y+22.287);
        float3 lamp=float3(.26,.41,.55)*fade*(.24+.91*exp(-h*h*41.));
        float3 stripe=float3(.033,.056,.068)*(1.-smoothstep(.028,.057,abs(h-.165)));
        return float3(.009,.021,.028)+lamp+stripe;
        """
        output(custom(m,code,dict(World=wp,Flow=clock),-213,-517),'EMISSIVE_COLOR')
        return
    if kind.startswith('Way'):
        setp(m,shading_model=u.MaterialShadingModel.MSM_UNLIT,two_sided=False)
        tex=data_node(m,'TextureSample',-656,-673,texture=passenger_image('PVG_'+kind))
        connect(uv,tex,'UVs')
        code="""float dim=1.-Night*.675;
        float scan=1.-.025*sin(Panel.y*36400.)*(1.-smoothstep(.00002,.00025,fwidth(Panel.y)));
        return Tex*Flux.y*dim*scan;"""
        output(custom(m,code,dict(Tex=tex,Flux=me,Night=day,Panel=uv),-273,-240),'EMISSIVE_COLOR')
        return
    if kind=='WalkDoor':
        # Interlock each sliding pair using distance to its jamb centre, shared in all vertices.
        code="""float3 p=float3(Centre.y,Centre.x,Height.x)*100.;
        float dist=length(float3(Eye.xy-p.xy,(Eye.z-p.z)*2.9));
        float amount=1.-smoothstep(140.,450.,dist);
        return float3(Direction.y,Direction.x,0)*208.*amount;"""
        output(custom(m,code,dict(Eye=eye,Centre=rg,Direction=uv,Height=br),-356,456),'WORLD_POSITION_OFFSET')
    if kind in ['WalkPane','WalkGlass','WalkDoor']:
        setp(m,blend_mode=u.BlendMode.BLEND_TRANSLUCENT,shading_model=u.MaterialShadingModel.MSM_UNLIT,two_sided=True)
        # Actual transparent windows at pedestrian level. Attenuate transparency far outside
        # the passenger precinct so the distant facade remains readable in the flight view.
        face=data_node(m,'TwoSidedSign',-1020,1190)
        vecs=dict(World=wp,Eye=eye,View=cam,Face=face,Night=day,UV=uv,Normal=normal,Flux=me)
        glass="""float3 v=normalize(View);
        float3 n=normalize(Normal);
        float3 r=reflect(-v,n);
        float dist=length(Eye-World)*.01;
        float edge=pow(1.-abs(dot(v,n)),3.7);
        float fade=smoothstep(78.,242.,dist)*saturate(Face);
        float horizon=smoothstep(-.32,.3,r.z);
        float3 hue=lerp(float3(.07,.13,.16),float3(.51,.73,.88),horizon);
        float2 c=World.yx*.01;
        float3 band=lerp(float3(.017,.044,.074),float3(.21,.32,.46),horizon);
        float3 ref0=lerp(hue*.55,band,fade)+float3(.038,.056,.069)*edge;
        float3 nightCol=lerp(float3(.018,.042,.069),float3(.069,.111,.157),horizon)
            +float3(.153,.121,.082)*(.5+.5*sin(floor((c.x+c.y)/6.)*2.2))*saturate(Face);
        float3 base=lerp(ref0,nightCol,Night);
        float alpha=lerp(.095+.19*edge,.95,fade);
        """
        if kind=='WalkGlass':glass+='alpha=min(.43,.128+.21*edge); base=lerp(base,float3(.14,.36,.42),.21);'
        if kind=='WalkDoor':glass+="""
        float strip=abs((World.z*.01-Eye.z*.01)+.24);
        float bandZ=abs(World.z*.01-Flux.x);
        float mark=max(1.-smoothstep(.045,.054,bandZ),1.-smoothstep(.014,.025,abs(bandZ-.112)));
        alpha=lerp(.11+edge*.18,1.,mark);
        base=lerp(base,float3(.14,.509,.75)*(1.-Night*.6),mark);
        """
        output(custom(m,glass+'return base;',vecs,-368,-460),'EMISSIVE_COLOR')
        if clipper:vecs['Passage']=clipper;glass+='alpha*=Passage;'
        output(custom(m,glass+'return alpha;',vecs,-368,-240,'FLOAT1'),'OPACITY')
        return
    if kind=='WalkOcean':
        setp(m,shading_model=u.MaterialShadingModel.MSM_UNLIT,two_sided=True)
        sea=head+"""
        float2 pt=World.xz*.01;
        pt.x+=.21*sin(pt.y*2.33+Flow*.48);
        pt.y+=q.n(pt*.53+Flow*.063)*.51;
        float flux=.28*q.n(pt*1.46+Flow*.05)+.35*q.n(pt*4.34-Flow*.094);
        float3 color=lerp(float3(.005,.072,.243),float3(.019,.758,1.521),saturate(.123+flux));
        float glow=1.-smoothstep(.004,.179,abs(q.n(pt*float2(.72,1.34)+Flow*.086)-.5));
        return color*(.53+.81*flux+.65*glow)*(1.-Night*.66);"""
        output(custom(m,sea,dict(World=wp,Flow=clock,RedGreen=rg,BlueR=br,Metres=uv,Night=day),-216,-385),'EMISSIVE_COLOR')
        return
    if kind in ['WalkLamp','WalkSky']:
        setp(m,shading_model=u.MaterialShadingModel.MSM_UNLIT)
        code='return float3(RG,B.x)*Intensity.y*(1.-.687*Night);'
        if kind=='WalkSky':code='return float3(RG,B.x)*lerp(Intensity.y,.019,Night);'
        output(custom(m,code,dict(RG=rg,B=br,Intensity=me,Night=day),-468,-325),'EMISSIVE_COLOR')
        return
    if kind in ('WalkPeople','WalkPace'):
        portrait,bodyenergy,ticket=inhabit(m,kind,uv,me,clock,wp)
    p=dict(RedGreen=rg,BlueR=br,Metres=uv,World=wp,View=cam,Normal=normal,Night=day,Emission=me)
    snippet=r"""
    float3 N=normalize(Normal);
    float y=World.z*.01;
    float d=length(ddx(World*.01))+length(ddy(World*.01));
    float close=1.-smoothstep(.006,.049,d);
    float2 plan=World.yx*.01;
    float glow=0.;
    float occlusion=1.;
    """
    glow='(.095+.083*abs(N.z))'
    rough='return BlueR.y;'
    if kind in ('WalkTile','WalkCarpet'):
        light=data_node(m,'TextureSample',-737,-929,texture=passenger_image('PVG_Indirect',True),sampler_type=u.MaterialSamplerType.SAMPLERTYPE_MASKS)
        connect(uv,light,'UVs')
        p['Baked']=light
        snippet+=r"""
        float beauty=q.n(plan*1.43)-.5;
        float scaleDetail=q.n(plan*26.2)-.5;
        float cluster=q.n(plan*47.)-.5;
        float aggregate=q.h(floor(plan*248.))-.5;
        float wear=q.n(plan*.42)-.5;
        float contact=pow(clamp(Baked.x,.1,1.),1.24);
        occlusion=contact;
        float3 warm=lerp(float3(.88,.957,1.09),float3(1.08,.95,.825),Baked.z);
        mult*=.69+Baked.y*.53;
        baseColor*=lerp(float3(1.,1.,1.),warm,.56);
        """
        if kind=='WalkTile':
            snippet+=r"""
            float2 grid=plan/1.20;
            float seam=max(q.seam(grid.x,.0020),q.seam(grid.y,.0020));
            float joint=max(q.seam(grid.x,.006),q.seam(grid.y,.006));
            float micro=(.43*aggregate+.29*cluster+.17*scaleDetail);
            float fleck=1.-smoothstep(.0,.086,abs(cluster+.10*aggregate-.316));
            mult+=.073*beauty+.041*wear+.047*(q.h(floor(grid))-.5)-.42*seam-.055*joint;
            mult+=(micro-.17*fleck)*close+.087*scaleDetail*(1.-close);
            float3 reflection=reflect(-View,N);
            float fres=pow(1.-saturate(abs(dot(N,View))),3.5);
            float2 r=plan+reflection.yx*(4.8/max(.1,abs(reflection.z)));
            float2 cell=abs(frac(r/float2(6.0,8.0)+.5)-.5);
            glow+=fres*.084*pow(saturate(1.-cell.x*12.),3.)*(.38+.62*Baked.y);
            """
            rough="""float k=q.n(Metres*1373.);
            return clamp(BlueR.y+.069*(k-.45)+.049*(q.n(World.yx*.042)-.5),.12,.44);"""
            glow='(.136+.245*Baked.y)'
        else:
            snippet+=r"""
            float2 woven=plan*float2(1.59,.75);
            float2 row=abs(frac(woven)-.5);
            float weft=q.h(floor(plan*float2(76.,207.)));
            float dye=q.n(woven*3.8+q.n(plan*.89)*3.4);
            mult+=.50*beauty+.44*wear+.35*(dye-.5)+.19*scaleDetail;
            mult+=(.72*aggregate+.67*cluster+.45*(weft-.5))*close;
            mult-=.12*max(q.seam(plan.x/.6,.004),q.seam(plan.y/.6,.004));
            """
            glow='(.087+.15*Baked.y)'
        snippet+='mult*=occlusion;'
    elif kind=='WalkOak':
        snippet+=r"""
        float2 wood=float2(s.y,s.x);
        float strip=q.h(floor(wood*float2(5.55556,.246)));
        float bend=.26*sin(wood.y*.79+sin(wood.x*1.31))+.73*q.n(wood*.29);
        float fiber=q.n(float2(wood.x*92.+bend*3.,wood.y*2.))-0.5;
        float grainwood=q.n(float2(wood.x*22.+bend*1.7,wood.y*.45))-.5;
        mult+=.134*(strip-.5)+.131*grainwood+.205*fiber*pointDetail;
        mult-=.68*q.seam(wood.x/.18,.023)+.29*q.seam(wood.y/4.06,.002);
        """
        glow='(.24+.106*max(.0,-N.z))'
    elif kind=='WalkCeiling':
        snippet+=r"""
        float2 g=s/float2(1.22,2.44);
        mult+=.033*patch+.014*fine+.026*(q.h(floor(g))-.5);
        mult-=.263*max(q.seam(g.x,.003),q.seam(g.y,.0023));
        float z=1.-smoothstep(.13,.245,length(frac(s*48.)-.5));
        mult-=.45*z*(1.-smoothstep(.005,.024,pix));
        """
        glow='(.174+.155*max(.0,-N.z))'
    elif kind=='WalkMove':
        p['Time']=clock
        snippet+=r"""
        mult+=.063*grain+.065*patch;
        mult-=.65*q.seam(s.y/.333-Time*2.,.02);
        mult-=.46*q.seam(s.x*30.,.096);
        """
    elif kind=='WalkLeaf':
        snippet+="""
        mult+=.32*patch+.17*grain+.39*fine;
        baseColor*=lerp(float3(1.,.92,.78),float3(.84,1.14,.61),q.n(plan*3.3));
        """
    elif kind=='WalkTactile':
        snippet+='mult+=.07*grain-.38*q.seam(s.x/.051,.095);'
    elif kind in ('WalkCabin','WalkBoardBridge','WalkSeatAir'):
        snippet+='mult+=.041*grain+.041*fine;'
        if kind=='WalkSeatAir':
            snippet+='mult+=(.038*sin(1477.*s.x)*cos(1681.*s.y)+.059*grain)*pointDetail*smoothstep(.5,.71,BlueR.y);'
        glow='(.072+.062*max(0.,N.z))'
    elif kind in ('WalkPeople','WalkPace'):
        p.update(Ticket=ticket,Seconds=clock)
        snippet+=portrait
    else:
        snippet+="""
        mult+=.045*patch+.024*grain*pointDetail+.037*fine*pointDetail;
        mult+=Emission.x*.104*(q.n(s*float2(.55,186.))-.5)*pointDetail;
        """
        glow='(.122+.081*max(.0,N.z))'
    albedo=custom(m,head+snippet+tail,p,-415,-490)
    output(albedo,'BASE_COLOR')
    rough_code=head.split('float3 baseColor=')[0]+rough
    output(custom(m,rough_code,dict(Metres=uv,BlueR=br,World=wp),-367,-181,'FLOAT1'),'ROUGHNESS')
    mask=data_node(m,'ComponentMask',-422,188,r=True,g=False,b=False,a=False)
    connect(me,mask);output(mask,'METALLIC')
    # Separate floor bounce and fixture response prevent both crushed soffits and hot signage.
    energy=r"""
    float diffuse="""+glow+r""";
    float3 ambient=baseColor*mult*diffuse*float3(1.,.986,.965);
    ambient*=1.-.565*Night;
    ambient*=1.-.43*Emission.x;
    float3 lamps=baseColor*max(.0,Emission.y)*(1.-.677*Night);
    return ambient+lamps+float3(.91,.922,.945)*glow*occlusion*(1.-Night*.81);"""
    if kind in ('WalkPeople','WalkPace'):energy=bodyenergy
    output(custom(m,head+snippet+energy,p,-355,457),'EMISSIVE_COLOR')

