"""Headless UE editor. Persist fully editable static meshes, materials, ISMs and a level."""
import unreal as u, os, pathlib,json,hashlib,math
root=pathlib.Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).parent
out=root/'Model'
qa=root/'Survey'
scope=os.environ.get('PVG_SCOPE','all')
lib=u.EditorAssetLibrary
ea=u.get_editor_subsystem(u.EditorActorSubsystem)
levels=u.get_editor_subsystem(u.LevelEditorSubsystem)
editor=u.get_editor_subsystem(u.UnrealEditorSubsystem)
tools=u.AssetToolsHelpers.get_asset_tools()
mel=u.MaterialEditingLibrary
V=u.Vector
R=u.Rotator
def pos(p):return V(p[1]*100,p[0]*100,p[2]*100)
def setp(obj,**values):
    for k,v in values.items():obj.set_editor_property(k,v)
    return obj
def loadfile(p):
    return json.loads(p.read_text(encoding='utf8'))
def save_json(p,o):p.write_text(json.dumps(o,ensure_ascii=False,indent=1),encoding='utf8')
def vec(v):return [v.y*.01,v.x*.01,v.z*.01]
def disk(name):return lib.load_asset(name) if lib.does_asset_exist(name) else None
def data_node(m,node,x,y,**props):
    return setp(mel.create_material_expression(m,getattr(u,'MaterialExpression'+node),x,y),**props)
def connect(n1,n2,dest='',src=''):
    if not mel.connect_material_expressions(n1,src,n2,dest):raise RuntimeError('Pin failed '+dest+' < '+src)
def output(n,prop,src=''):
    assert mel.connect_material_property(n,src,getattr(u.MaterialProperty,'MP_'+prop)),prop
def custom(m,code,pins,x,y,out='FLOAT3'):
    inputs=[setp(u.CustomInput(),input_name=k) for k in pins]
    v=data_node(m,'Custom',x,y,inputs=inputs,output_type=getattr(u.CustomMaterialOutputType,'CMOT_'+out),code=code,description='PVG • metric shading')
    for key,node in pins.items():connect(node,v,key)
    return v
# The only noise functions derive from analytic hashes. Coordinates are expressed in metres.
head=r'''
struct AtlasFields {
float h(float2 uv){
 float3 p=frac(float3(uv.xyx)*float3(.1031,.11369,.13787));
 p+=dot(p,p.yzx+19.19);
 return frac((p.x+p.y)*p.z);
}
float n(float2 p) {
 float2 a=floor(p); float2 b=frac(p);b=b*b*(3.0-2.0*b);
 return lerp(lerp(h(a),h(a+float2(1,0)),b.x),lerp(h(a+float2(0,1)),h(a+1.0),b.x),b.y);
}
float seam(float coord,float width){
 float f=max(fwidth(coord),.0001);float v=abs(frac(coord+.5)-.5);
 return (1.-smoothstep(width*.5,width+f*.62,v))*saturate(width*3./f);
}
};
AtlasFields q;
float3 baseColor=float3(RedGreen,BlueR.x);
float2 s=Metres;
float2 xy=World.yx*.01;
float grain=q.n(s*4.4)-.5;
float patch=q.n(s*.136)-.5;
float fine=q.n(s*18.9)-.5;
float pix=max(length(ddx(s)),length(ddy(s)));
float pointDetail=saturate(.65/pix);
float mult=1.;
'''
snippets={
'Earth':"""float extent=length(xy);
float warp=q.n(xy*.0008)-.5;
float fade=1.-smoothstep(8080.,12190.,extent+warp*690.);
float3 terrain=pow(max(EarthRgb,float3(.0,.0,.0)),.8)*float3(.68,.82,.92);
float3 balance=lerp(terrain,.58*terrain+.42*baseColor,.22);
float2 fieldcoord=xy/float2(46.,91.);
float blocks=q.h(floor(fieldcoord))+q.h(floor(fieldcoord*.46))*.67-.84;
baseColor=lerp(baseColor,balance,fade);
mult+=(.15+.206*(1.-fade))*blocks+.22*patch+.22*grain*pointDetail+.14*fine*pointDetail;
mult+=.25*(q.n(xy*.034)-.5)+.15*(q.n(xy*.0049)-.5);""",
'Mosaic':r'''float2 meadow=s+float2(q.n(s*.014),q.n(s.yx*.021))*4.;
float3 observed=pow(min(.89,max(.006,EarthRgb)),.87)*float3(.68,.81,.87);
float3 tempered=lerp(baseColor,observed,.78);
float nd=dot(tempered,float3(.32,.55,.13));
float v=q.n(meadow*float2(.069,.018))*.35+q.n(meadow*.019)*.35+.16*q.n(s*.24)+.14*q.n(s*.004);
baseColor=lerp(tempered,nd*float3(.92,1.04,.94),.082);
float rows=q.n(s*float2(.59,.027)+2.*v)-.5;
mult+=.64*(v-.49)+.23*rows+.22*patch+.2*grain*pointDetail+.15*fine*pointDetail;''',
'Finish':r'''mult+=.025*patch+.022*grain*pointDetail;''',
'Facade':r'''float2 grid=s/float2(2.1,1.55);
mult+=.026*patch-.18*max(q.seam(grid.x,.007),q.seam(grid.y,.012));''',
'Glass':r'''float2 grid=s/float2(2.55,1.85);
float a=q.h(floor(grid));float mullion=max(q.seam(grid.x,.012),q.seam(grid.y,.019));
float sky=dot(Normal,View);
float highlight=pow(1.-saturate(abs(sky)),3.5);
float3 refl=reflect(-View,Normal);
float c=q.n(refl.xy*6+refl.z*2.5+s*.002);
baseColor=lerp(baseColor*(.70+.46*a),float3(.238,.349,.437)*(.72+.45*c),.14+.53*highlight);
float3 reflected=lerp(float3(.045,.064,.070),float3(.43,.58,.74),smoothstep(-.13,.14,refl.z+.035*c));
float lintel=smoothstep(.85,.96,frac(s.y*.27))*.21;
baseColor=lerp(baseColor,reflected,.11+.13*highlight);
mult*=1.-lintel;
mult*=1.-mullion*.57;''',
'Asphalt':r'''mult+=.19*patch+.062*(q.n(s*.017)-.5)+.26*grain*pointDetail+.16*fine*pointDetail;''',
'Road':r'''mult+=.16*patch+.26*grain*pointDetail+.20*fine*pointDetail;''',
'Runway':r'''float2 slabs=s/float2(5.,6.);
float joint=max(q.seam(slabs.x,.005),q.seam(slabs.y,.003));
mult+=.14*patch+.16*grain*pointDetail+.12*fine*pointDetail;
mult+=.055*(q.h(floor(slabs))-.5)-joint*.21;
mult+=.105*(q.n(s*float2(.55,.019))-.5);''',
'Slabs':r'''float2 slabs=s/float2(5.,5.);
float j=max(q.seam(slabs.x,.0045),q.seam(slabs.y,.0045));
float2 cell=floor(slabs);
mult+=.137*(q.h(cell)-.5)+.095*(q.h(floor(cell/5))-.5)+.135*patch+.18*grain*pointDetail;
mult-=.53*j;
mult-=.055*max(q.seam(slabs.x,.035),q.seam(slabs.y,.035));
mult+=.14*(q.n(s*.046)-.5);
mult*=.895-.075*abs(q.n(s*.006)-.5);
baseColor*=lerp(float3(.98,.999,1.03),float3(1.019,1.,.96),q.n(s*.021));''',
'Paint':r'''mult+=.13*patch+.12*fine*pointDetail+.16*grain*pointDetail;''',
'Grass':r'''float v=q.n(s*.015)*.34+q.n(s*.04)*.18+.21*q.n(s*.003)+.16*q.n(s*.097)+.11*q.n(s*.84);
float3 dry=float3(1.15,1.025,.95);
float3 wet=float3(.69,.92,1.06);
baseColor*=lerp(wet,dry,smoothstep(.31,.68,v));
float stripes=sin(s.x*.425+.5);
mult+=.66*(v-.5)+.23*patch+.28*grain*pointDetail+.23*fine*pointDetail+.027*stripes+.012*sin(s.x*.88);
mult+=.071*(q.n(s*float2(.21,.001))-.5);''',
'Dirt':r'''mult+=.22*patch+.28*(q.n(s*.023)-.5)+.29*grain*pointDetail+.25*(q.n(s*float2(.22,.006))-.5);''',
'Roof':r'''float rib=q.seam(s.x/.57,.033);
float joint=q.seam(s.y/8.,.0028);
mult+=.085*patch+.044*grain*pointDetail+.10*(q.h(floor(s/float2(1.14,16)))-.5);
mult-=.18*rib+.32*joint;''',
'Water':r'''float ripple=q.n(s*float2(.2,.95))+q.n(s*float2(.091,.24))-1.;
float current=q.n(float2(s.x*.0009-s.y*.0011,s.y*.0002)+q.n(s*.0003))-.5;
float silt=q.n(s*.00031)-.5;
mult+=.25*ripple+.23*(q.n(s*.002)-.5)+.22*current+.16*silt;
baseColor=lerp(baseColor,baseColor*float3(1.24,1.06,.95),saturate(current*1.42+.46));
float fres=pow(1.-saturate(abs(View.z)),3.);
baseColor=lerp(baseColor,float3(.34,.46,.53),.27*fres);''',
'Beacon':'mult=1.;',
'Leaves':r'''mult+=.27*patch+.59*grain*pointDetail+.43*fine*pointDetail;
float spot=q.h(floor(s/.15))-.5;
mult+=.33*spot*pointDetail;
baseColor*=float3(1.01,1.07,.95);''',
'Stone':r'''mult+=.16*patch+.22*grain*pointDetail+.16*(q.n(s*.032)-.5);'''
}
tail='return max(float3(0.0001,0.0001,0.0001),baseColor*mult);'
folder='/Game/Atlas/Materials'
def rastertex():
    path='/Game/Atlas/Terrain/PVG_Estuary'
    tex=disk(path)
    if not tex:
        task=setp(u.AssetImportTask(),filename=str(out/'PVG_Estuary.png'),destination_path='/Game/Atlas/Terrain',
               destination_name='PVG_Estuary',automated=True,replace_existing=True,save=True)
        tools.import_asset_tasks([task])
        tex=disk(path)
    assert tex
    setp(tex,srgb=True,never_stream=True)
    lib.save_loaded_asset(tex)
    return tex
_response=None
def response():
    global _response
    if _response is not None:return _response
    path='/Game/Atlas/Terrain/PVG_Surface'
    pic=out/'PVG_Surface.png'
    tex=disk(path)
    file=qa/'surface.sha256'
    digest=hashlib.sha256(pic.read_bytes()).hexdigest()
    if not tex or not file.is_file() or file.read_text('utf8').strip()!=digest:
        task=setp(u.AssetImportTask(),filename=str(pic),destination_path='/Game/Atlas/Terrain',
               destination_name='PVG_Surface',automated=True,replace_existing=True,save=True)
        tools.import_asset_tasks([task])
        tex=disk(path)
        assert tex
        setp(tex,srgb=False,never_stream=True,compression_settings=u.TextureCompressionSettings.TC_MASKS)
        assert lib.save_loaded_asset(tex,only_if_is_dirty=False)
        file.write_text(digest,'utf8')
    _response=tex
    return tex
exec((root/'BuildTools'/'people_ue.py').read_text('utf-8-sig'))
exec((root/'BuildTools'/'inside_ue.py').read_text('utf-8-sig'))
exec((root/'BuildTools'/'boarding_ue.py').read_text('utf-8-sig'))
def surface(kind):
    name='M_'+kind;path=folder+'/'+name
    material=disk(path)
    portal=kind.startswith(('Joint_','Terminal_'))
    legacy=kind.startswith('Joint_')
    if portal:kind=kind.split('_',1)[1]
    inside=kind.startswith(('Walk','Way'))
    if material and not (scope=='cast' and kind in ('WalkPeople','WalkPace')) and scope not in ['style','rebuild',kind] and not (portal and scope=='bridge') and not (inside and (scope=='inside' or kind.startswith('Way') or kind in ('WalkTile','WalkCarpet'))):return material
    if not material:material=tools.create_asset(name,folder,u.Material,u.MaterialFactoryNew())
    assert material
    mel.delete_all_material_expressions(material)
    setp(material,two_sided=True)
    if hasattr(mel,'set_base_material_usage'):mel.set_base_material_usage(material,u.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
    else:mel.set_material_usage(material,u.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
    uv,rg,br,me=[data_node(material,'TextureCoordinate',-1050,-500+j*190,coordinate_index=j) for j in range(4)]
    wp=data_node(material,'WorldPosition',-1050,320)
    cam=data_node(material,'CameraVectorWS',-1050,495)
    normal=data_node(material,'PixelNormalWS',-1050,660)
    daylight=data_node(material,'ScalarParameter',-800,750,parameter_name='Night',default_value=0.)
    clipper=portal_visibility(material,wp,legacy) if portal else None
    if clipper and kind not in ['WalkPane','WalkGlass','WalkDoor']:
        setp(material,blend_mode=u.BlendMode.BLEND_MASKED)
        output(clipper,'OPACITY_MASK')
    if kind=='WalkReader':door_motion(material,wp,uv)
    if inside:
        walk_surface(material,kind,uv,rg,br,me,wp,cam,normal,daylight,clipper)
        mel.recompile_material(material)
        assert lib.save_loaded_asset(material,only_if_is_dirty=False),path
        return material
    if kind=='NightSky':
        setp(material,blend_mode=u.BlendMode.BLEND_ADDITIVE,shading_model=u.MaterialShadingModel.MSM_UNLIT)
        code=head.split('float3 baseColor=')[0]+"""
float3 v=-normalize(View);
float angle=max(-.05,v.z);
float west=saturate(-.83*v.y+.38*v.x+.33);
float haze=exp(-12.*abs(angle));
float3 deep=float3(.0012,.0024,.0067)+float3(.0026,.005,.012)*exp(-3.*max(angle,0.));
float3 urban=lerp(float3(.003,.008,.016),float3(.027,.020,.019),west);
float2 coords=v.xy/max(.09,angle+.09)*.87+float2(35.8,72.9);
float layer=.54*q.n(coords)+.28*q.n(coords*2.27)+.13*q.n(coords*5.1)+.05*q.n(coords*11.);
float cloud=smoothstep(.395,.738,layer)*(.78+.22*q.n(coords*17.));
float3 mist=(float3(.0038,.0057,.0096)+west*float3(.013,.007,.003))*cloud;
float2 s=v.xy*166.0/(v.z+1.03);
float2 cell=floor(s);
float2 off=frac(s)-.5;
float star=smoothstep(.995,1.,q.h(cell))*exp2(-175.*dot(off,off))*smoothstep(.08,.27,angle)*(1.-cloud)*.19;
float3 colour=deep+urban*haze+mist+star;
return colour*smoothstep(.4,1.,Night)*smoothstep(-.054,.004,angle);
"""
        output(custom(material,code,dict(View=cam,Night=daylight),-110,-440),'EMISSIVE_COLOR')
        mel.recompile_material(material)
        assert lib.save_loaded_asset(material,only_if_is_dirty=False),path
        return material
    if kind=='Optic':
        setp(material,blend_mode=u.BlendMode.BLEND_ADDITIVE,shading_model=u.MaterialShadingModel.MSM_UNLIT)
        eye=data_node(material,'CameraPositionWS',-992,295)
        delta=custom(material,"""
float3 V=Eye-World;
float D=max(1.,length(V)); V/=D;
float3 A=normalize(cross(V,abs(V.z)<.99?float3(0,0,1):float3(0,1,0)));
float3 B=normalize(cross(A,V));
float size=Night>.005?saturate(Night*7.)*clamp(.0029*D,30.,2700.)*BlueR.y:0.;
return (A*Disc.x+B*Disc.y)*size-float3(Disc.y,Disc.x,0)*6.3;
""",dict(Eye=eye,World=wp,Disc=uv,Night=daylight,BlueR=br),-453,-89)
        output(delta,'WORLD_POSITION_OFFSET')
        energy=custom(material,"""
float2 d=Disc;float t=dot(d,d);
float disk=exp2(-49.*t)+.049*exp2(-9.8*t)+.004*exp2(-4.7*t);
float3 colour=float3(RedGreen,BlueR.x);
float len=length(Eye-World);
float kind=abs(Emission.x);
float side=((Eye.x-World.x)-.00006*(Eye.y-World.y))*sign(Emission.x)/max(1.,len);
float approach=smoothstep(-.14,.14,side);
if(kind>.5 && kind<2.5)colour=lerp(float3(1.,.05,.012),colour,approach);
if(kind>2.5 && kind<3.5)colour=lerp(float3(1.,.562,.02),colour,approach);
if(kind>3.5)colour*=lerp(.18,1.,approach);
return Night*colour*Emission.y*disk*(1.-smoothstep(620000.,1050000.,len));
""",dict(Disc=uv,RedGreen=rg,BlueR=br,Emission=me,Night=daylight,Eye=eye,World=wp),-182,-470)
        output(energy,'EMISSIVE_COLOR')
        mel.recompile_material(material)
        assert lib.save_loaded_asset(material,only_if_is_dirty=False),path
        return material
    pins=dict(RedGreen=rg,BlueR=br,Metres=uv,World=wp,View=cam,Normal=normal)
    if kind in ['Earth','Mosaic']:
        albedo=data_node(material,'TextureSample',-766,-780,texture=rastertex())
        coord=custom(material,'return float2(0.5,0.5)+float2(Metres.x,-Metres.y)/24576.0;',dict(Metres=uv),-1080,-800,'FLOAT2')
        connect(coord,albedo,'UVs')
        pins['EarthRgb']=albedo
    ground=kind in ['Road','Slabs','Asphalt','Paint','Runway','Grass','Dirt','Stone','Earth','Mosaic']
    field=kind in ['Glass','Facade','Roof','Finish','Leaves'] or ground
    addon=''
    if field:
        response_node=data_node(material,'TextureSample',-760,-1150,texture=response(),sampler_type=u.MaterialSamplerType.SAMPLERTYPE_MASKS)
        coord=custom(material,'return float2(3584.0,3968.0)/8192.0+float2(World.y,-World.x)/819200.0;',dict(World=wp),-1090,-1140,'FLOAT2')
        connect(coord,response_node,'UVs')
        pins['Impulse']=response_node
        addon='float fadeGround=1.-smoothstep(3936.,4095.,max(abs(xy.x-512.),abs(xy.y+128.)));\n'
        if ground:
            addon+='float influence=fadeGround*(1.-smoothstep(.16,2.7,World.z*.01)); mult*=1.-.78*Impulse.x*influence;\n'
            if kind not in ['Grass','Dirt','Earth','Paint','Stone','Mosaic']:
                addon+='mult*=max(.38,1.-Impulse.y*(.64+.22*patch+.18*grain)*influence);\n'
        else:
            addon+='mult*=1.-.47*Impulse.x*fadeGround*(1.-smoothstep(.02,8.1,World.z*.01));\n'
    base=custom(material,head+snippets[kind]+'\n'+addon+tail,pins,-490,-500)
    output(base,'BASE_COLOR')
    r=data_node(material,'ComponentMask',-450,90,r=False,g=True,b=False,a=False)
    connect(br,r);output(r,'ROUGHNESS')
    t=data_node(material,'ComponentMask',-450,245,r=True,g=False,b=False,a=False)
    connect(me,t);output(t,'METALLIC')
    factor='(.004 + Night*.57)' if kind!='Beacon' else '(.25+Night*1.3)'
    em='float3 C=float3(RedGreen,BlueR.x); return C*Emission.y*'+factor+';'
    if kind=='Glass':
        em='float3 C=float3(RedGreen,BlueR.x); float g=frac(sin(dot(floor(Metres/float2(5.1,3.7)),float2(17.91,24.3)))*154.2);return Night*lerp(float3(.18,.23,.29),float3(.82,.65,.42),g)*(.085+g*.42)*(.13+Emission.y)+.005*C;'
    output_pins=dict(RedGreen=rg,BlueR=br,Emission=me,Night=daylight,Metres=uv)
    if field:
        output_pins.update(Impulse=response_node,World=wp,Albedo=base)
        strength=.64 if ground else .49 if kind=='Finish' else .16
        em=em.replace('return ','float3 raised=')+"""
float2 loc=World.yx*.01-float2(512.,-128.);
float zone=1.-smoothstep(3936.,4095.,max(abs(loc.x),abs(loc.y)));
float height=1.-.78*smoothstep(1.1,33.,World.z*.01);
float3 lamp=lerp(float3(.79,.87,1.),float3(1.,.844,.58),saturate(Impulse.z*1.25));
float3 bounce=Albedo*float3(.011,.019,.037);
return raised+Night*bounce+Night*Albedo*pow(max(0.0,Impulse.z),.79)*zone*height*lamp*"""+str(strength)+';'
    outEm=custom(material,em,output_pins,-370,500)
    output(outEm,'EMISSIVE_COLOR')
    mel.recompile_material(material)
    assert lib.save_loaded_asset(material,only_if_is_dirty=False),path
    return material
def make_sky():
    def spawn(c,p=(0,0,50),rot=R(),name=''):
        a=ea.spawn_actor_from_class(c,pos(p),rot);a.set_actor_label('PVG_'+name)
        a.set_folder_path('00_Lighting')
        return a
    sun=spawn(u.DirectionalLight,(20,-30,550),R(pitch=-40,yaw=124),'Sun')
    comp=sun.get_component_by_class(u.DirectionalLightComponent)
    comp.set_mobility(u.ComponentMobility.MOVABLE)
    setp(comp,intensity=9.45,atmosphere_sun_light=True,use_temperature=True,temperature=6350.,light_source_angle=1.25,
         dynamic_shadow_distance_movable_light=165000.,dynamic_shadow_cascades=5,cascade_distribution_exponent=2.0,
         shadow_bias=.43,shadow_slope_bias=.43,cast_cloud_shadows=False)
    sky=spawn(u.SkyAtmosphere,(0,0,-.2),name='Atmosphere')
    atm=sky.get_component_by_class(u.SkyAtmosphereComponent)
    setp(atm,rayleigh_scattering_scale=.0331,mie_scattering_scale=.0037,aerial_pespective_view_distance_scale=.562)
    skyl=spawn(u.SkyLight,(0,0,370),name='Ambient')
    sc=skyl.get_component_by_class(u.SkyLightComponent)
    sc.set_mobility(u.ComponentMobility.MOVABLE)
    setp(sc,real_time_capture=True,intensity=1.47,lower_hemisphere_is_black=False)
    cloud=spawn(u.VolumetricCloud,(0,0,250),name='Clouds')
    cc=cloud.get_component_by_class(u.VolumetricCloudComponent)
    setp(cc,layer_bottom_altitude=7.4,layer_height=3.6,view_sample_count_scale=1.0)
    sky_material=disk('/Engine/EngineSky/VolumetricClouds/m_SimpleVolumetricCloud_Inst')
    if sky_material:setp(cc,material=sky_material)
    fog=spawn(u.ExponentialHeightFog,(0,0,0),name='EstuaryHaze')
    fc=fog.get_component_by_class(u.ExponentialHeightFogComponent)
    setp(fc,fog_density=.00255,fog_height_falloff=.25,start_distance=5500.,fog_max_opacity=.68,
         fog_inscattering_luminance=u.LinearColor(.59,.735,.87,1.0))
    pp=spawn(u.PostProcessVolume,(0,0,120),name='Grade')
    st=pp.get_editor_property('settings')
    for name,value in dict(auto_exposure_min_brightness=1.4,auto_exposure_max_brightness=1.4,auto_exposure_bias=.32,
                           bloom_intensity=.39,vignette_intensity=.26,ambient_occlusion_intensity=.95,
                           ambient_occlusion_radius=140.,motion_blur_amount=0.,lens_flare_intensity=.0,
                           color_saturation=u.Vector4(1.,1.,1.,1.045)).items():
        setp(st,**{'override_'+name:True,name:value})
    setp(pp,unbound=True,settings=st)
    start=spawn(u.PlayerStart,(-1220,-2690,1190),R(pitch=-22,yaw=22),name='Start')
    start.set_folder_path('00_Cameras')
def load_map(target):
    if not lib.does_asset_exist(target):assert levels.new_level(target)
    else:
        assert levels.load_level(target)
        actors=[a for a in ea.get_all_level_actors() if a.get_actor_label().startswith('PVG_')]
        if actors:ea.destroy_actors(actors)
    return editor.get_editor_world()
def build():
    seen={}
    for p in sorted(out.glob('*.json')):
        if p.stem=='Calibration' or p.stem.startswith('_'):continue
        d=loadfile(p)
        if 'meshes' not in d:continue
        for m in d['meshes']:
            if m['prefab'] and not m.get('placements'):continue
            if m['name'] in seen:raise ValueError('duplicate '+m['name'])
            seen[m['name']]=m
    assert seen,'No assets'
    cachefile=qa/'ue_cache.json'
    cache=loadfile(cachefile) if cachefile.is_file() else {}
    styles={k:surface(k) for k in sorted({a['material'] for a in seen.values()})}
    covers={k:surface(k) for k in sorted({bridge_style(n,a['material']) for n,a in seen.items()}-{None})}
    response()
    if (out/'PVG_Plan.png').exists():
        exec((root/'BuildTools'/'plan_import.py').read_text('utf8'),{})
    u.log('PVG materials ready')
    path='/Game/Airport/Pudong'
    world=load_map(path)
    make_sky()
    audit=[]
    for seq,(name,d) in enumerate(seen.items()):
        target='/Game/Atlas/Geometry/'+name
        key=d['sha256']+d['material']+('CastLOD1' if d['material'] in ('WalkPeople','WalkPace','WalkSeatAir') or name.startswith('Onboard/Air_') else 'LOD1' if name.startswith(('Fleet/','Traffic/V','Transit/DeckCar','Trees/Grove')) else '02')
        mesh=disk(target) if scope!='rebuild' and cache.get(name)==key else None
        if not mesh:
            if lib.does_asset_exist(target):lib.load_asset(target)
            mesh=u.PVGImport.read_model(str(out/'Geometry'/(name+'.pvg')),target,styles[d['material']])
            assert mesh,name
            assert lib.save_loaded_asset(mesh,only_if_is_dirty=False),name
            cache[name]=key
            if seq%10==0:save_json(cachefile,cache)
        label='PVG_'+name.replace('/','_')
        count=u.PVGImport.face_count(mesh)
        if d['prefab']:
            transforms=[]
            for x,y,z,yaw,sx,sy,sz in d['placements']:
                transforms.append(u.Transform(location=pos((x,y,z)),rotation=R(yaw=yaw),scale=V(sy,sx,sz)))
            actor=u.PVGImport.scatter(world,mesh,label,transforms,d['dist'],d['shadow'])
            assert actor,name
        else:
            actor=ea.spawn_actor_from_class(u.StaticMeshActor,pos(d['at']))
            actor.set_actor_label(label)
            c=actor.static_mesh_component
            c.set_static_mesh(mesh)
            c.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
            c.set_cast_shadow(d['shadow'])
            if d['dist']:setp(c,ld_max_draw_distance=float(d['dist']*100))
        # The passenger shuttle animates only these component groups in play.
        # Tag the root explicitly because actor labels are not available in cooked games.
        if name.startswith('Inside/') and name.split('/')[-1].startswith('APM'):
            comp=actor.get_component_by_class(u.StaticMeshComponent)
            if comp:
                comp.set_mobility(u.ComponentMobility.MOVABLE)
                tag='PVGMetro_'+name.split('/')[1]+'_'+name.split('/')[-1].split('_')[0]
                setp(actor,tags=[u.Name(tag)])
        covering=bridge_style(name,d['material'])
        if covering:
            actor.get_component_by_class(u.StaticMeshComponent).set_material(0,covers[covering])
        if name.startswith(('Onboard/Jet','Onboard/View')):
            actor.set_actor_hidden_in_game(True)
            setp(actor,tags=[u.Name('PVGJet_'+name[-3:])])
        actor.set_folder_path('PVG/'+name.rsplit('/',1)[0])
        b=mesh.get_bounds()
        center=[x+y for x,y in zip(vec(b.origin),d['at'])]
        half=vec(b.box_extent)
        bb=[[x+s*y for x,y in zip(center,half)] for s in [-1,1]]
        err=max(abs(a-b) for p,q in zip(bb,d['bbox']) for a,b in zip(p,q))
        audit.append(dict(name=name,n=count,source=d['triangles'],placed=len(d['placements']) if d['prefab'] else 1,mesh_bounds=bb,err=err))
        if err>.15 or count<=0:raise ValueError(audit[-1])
        if seq%20==0:u.log('PVG mesh '+str(seq)+' / '+str(len(seen)))
    save_json(cachefile,cache)
    eye=pos((-1125.,-2520.,1450.))
    u.PVGImport.perspective_view(world,True,eye,u.MathLibrary.find_look_at_rotation(eye,pos((110.,210.,5.))))
    assert levels.save_current_level()
    save_json(qa/'ue_assembly.json',audit)
    u.log('PVG BUILD COMPLETE '+str(len(audit)))
build()
