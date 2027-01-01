"""Extract a delivery report from local scene data and UE runtime logs.
A full build / test workspace is required. The source package also includes the resulting JSON.
"""
from pathlib import Path
import argparse, hashlib, json, re
from collections import Counter

ROOT=Path(__file__).resolve().parents[1]
S=ROOT/'Survey'
I=S/'Inside'
R=ROOT/'Renders'
OUT=ROOT/'Walk'
WIN=OUT/'Windows'
DATA=ROOT/'PVGAtlas/Content/PassengerData'
def get(f):return json.loads(f.read_bytes())
def qa(key):return get(I/(key+'.json'))
def log(path):return path.read_text('utf-8-sig',errors='replace')
def finished(path):
    content=log(path)
    assert not re.search(r'Fatal error:|Assertion failed:|Failed to compile Material|PVG_WALK_STOP|PVG_WALK_CHECK .+ FAIL',content),path
    assert 'LogExit: Exiting' in content or 'Log file closed' in content,path
    return content
def row(content,key):
    lines=re.findall('(?:^| )PVG_'+key+r' ([^\n\r]+)',content,flags=re.M)
    assert len(lines)==1,(key,len(lines))
    return {k:float(value) if '.' in value else int(value) for k,value in re.findall(r'(\w+)=([0-9.]+)',lines[0])}
def sha(f):
    with f.open('rb') as a:return hashlib.file_digest(a,'sha256').hexdigest()
def building(name):
    a='package_'+name+'.log'
    report=log(S/a)
    assert 'BUILD SUCCESSFUL' in report and 'Success - 0 error(s), 0 warning(s)' in report
    assert 'Failed to compile Material' not in report
    files=['PVGAtlas.exe','PVGAtlas/Binaries/Win64/PVGAtlas.exe']
    files+=[x.relative_to(WIN).as_posix() for x in sorted((WIN/'PVGAtlas/Content/Paks').glob('*')) if x.suffix in ('.ucas','.pak','.utoc')]
    verified={}
    for file in files:
        val=sha(WIN/file)
        assert val==sha(ROOT/name/'Windows'/file),file
        verified[file]=val
    return dict(log=a,cook_errors=0,cook_warnings=0,sha256=verified)
def space():
    w=get(DATA/'PVG_Walk.json')
    idx=qa('Index')
    assert idx==w['spots']
    kinds=Counter(q['type'] for q in idx)
    actions=Counter(q['kind'] for q in w['motion'])
    test=qa('WalkQA')
    for key in ('dead_links','unreachable','overlaps'):assert not test[key]
    routes=qa('Routes')
    assert routes['components']==1 and routes['stops']==len(idx)
    surface=qa('WalkSurface')
    assert surface['pass_checks'] and surface['totals']['conflicts']==0
    assert surface['totals']['triangles']==routes['cells'] and surface['anchors']==len(idx)+2*len(w['portals'])
    assert surface['components']['no_train']==3 and surface['components']['all']==1
    assert not (qa('Audit') or qa('Fixtures') or qa('Overhang'))
    inst=qa('StaticInstances')
    assert not (inst['floors'] or inst['types'] or qa('PeopleQA')['crossings'])
    assert sum(actions.values())==inst['counts']['dynamic']==qa('PeopleQA')['active']
    assert sum(len(v['seats']) for v in w['floors'])==sum(q for q in qa('Seats').values() if type(q)==int)
    m=get(ROOT/'Model/Interior.json')['meshes']
    src=get(ROOT/'Data/Passenger/References.json')
    assert len(qa('Timetable')['gates'])==kinds['gate'] and len(qa('Timetable')['belts'])==kinds['belt']
    assert qa('Timetable')['simulated']
    mapinfo=dict(sources={k:len(src[k]) for k in ('maps','services','photography')},eye=w['eye'],body=w['radius'],
      layers=len(w['floors']),positions=len(idx),directory=len(idx)-kinds['view'],categories=kinds,actions=actions,
      stations=Counter(q['kind'] for q in w['portals']),moving_walkways=len(w['belts']),lights=len(w['emitters']),
      surface=round(sum(q['free'] for q in test['floors']),2),corrected=len(test['collisionCorrections']),
      max_change_m=max(t[2] for t in test['collisionCorrections']),signs=len(qa('signage')),sign_sheets=len(list((ROOT/'Model').glob('PVG_Way*.png'))),
      walk_cells=routes['cells'],links=routes['links'],described_meshes=len(m),template_triangles=sum(x['triangles'] for x in m),
      seats=sum(len(v['seats']) for v in w['floors']),fixed=inst['counts']['fixed'],sha256={k:sha(DATA/k) for k in ('PVG_Walk.json','PVG_Routes.bin')})
    mapinfo['coverage']=surface['totals']
    return mapinfo
def scene():
    b=get(S/'blender_reopen.json')
    u=get(S/'ue_reopen.json')
    assert b['pass'] and u['pass']
    assert all(b[k]==u[k] for k in ('digest','mesh_total','placements'))
    assert u['lod0_differences']=={'Aprons/Service_pads':[5163,5161]}
    return dict(digest=b['digest'],meshes=b['mesh_total'],objects=b['placements'],ue0=u['triangles'],blender=b['triangles'],
        cams=b['camera_total'],embedded=len(b['packed']),ue_bounds_m=u['max_bound_err_m'],blender_offset_m=b['translation_err_m'])
def routes(area):
    base=finished(I/'AllPairs.log')
    pair=row(base,'MATRIX_DONE')
    train=row(base,'MATRIX_RAIL')
    assert pair['failed']==0 and pair['ok']==pair['goals']*pair['origins']==area['positions']**2
    assert train['detours']==0 and sum(train.values())==pair['ok']
    quick=finished(I/'GateDirections.log')
    screen=finished(R/'FinalRoutes/engine.log')
    gates=row(screen,'DEPARTURE_CHECK')
    doors=row(screen,'ENTRY_CHECK')
    coming=row(screen,'RETURN_CHECK')
    assert coming['belts']==area['categories']['belt'] and coming['failed']==0 and coming['journeys']>0
    assert 'PVG_RETURN S2_G171 belt28 PASS desired=2 trains=1 cabin=2 arrivals=2' in quick
    for source in (base,quick):
        assert row(source,'RETURN_CHECK')==coming
        assert row(source,'DEPARTURE_CHECK')==gates and row(source,'ENTRY_CHECK')==doors
    assert gates['gates']==area['categories']['gate'] and gates['failed']==doors['failed']==0
    starts=Counter(q['level'] for q in qa('Index') if q['type'] in ('door','island'))
    assert doors['journeys']==sum(starts['T'+q['id'][1]+'3'] for q in qa('Index') if q['type']=='gate')
    check=row(screen,'ROUTE_CHECK')
    assert check['failed']==0 and check['ok']==area['positions']*12
    directions=re.findall(r'PVG_DEPARTURE (\S+) PASS desired=(\d) passage=(\d) count=(\d) boarding=(\d) cabin=(\d) exit=(\d)',quick)
    assert len(directions)==gates['gates']
    for key,want,first,n,start,car,end in directions:
        assert first==want and ((key.startswith('S') and n=='1' and start==car==end==want) or (key.startswith('T') and n=='0'))
    split=Counter(k[:2]+(' domestic' if flow=='1' else ' international') for k,flow,*_ in directions)
    return dict(all=pair,train=train,departure=gates,entries=doors,arrivals=coming,packaged=check,gate_types=split)
def runtime(name):
    content=finished(R/name/'engine.log')
    stats=row(content,'WALK_DONE')
    assert stats['failures']==0 and stats['targets']==32 and stats['metres']>10000
    places=row(content,'PLACE_CODES')
    assert places['faults']==0
    stats['directions']=places['tested']
    checks=re.findall(r'PVG_WALK_CHECK (\S+) PASS',content)
    for item in ('sealed-at-speed','reenter','free-seat','seated','steer','resume','manual','stereo-mix','chinese-query','pa-off','pa-on','search-gate','jump-code'):
        assert item in checks,item
    stats['checks_passed']=len(checks)
    stats['audio']=row(content,'STREAM')
    stats['shuttles']=len(re.findall(r'PVG_BOARD \S+ train',content))
    leg=content.split('PVG_WALK_CHECK Porcelain PASS')[1].split('PVG_WALK_CHECK C77baby PASS')[0]
    assert 'PVG_BOARD' in leg and ' train' not in leg and 'T2B' not in leg and 'S2B' not in leg,leg[:300]
    stats['museum_to_family']=re.findall(r'PVG_BOARD ([^\r\n]+)',leg)
    back=content.rsplit('PVG_WALK_CHECK S2_G171 PASS',1)[1].split('PVG_WALK_CHECK belt28 PASS')[0]
    stats['g171_to_belt28']=re.findall(r'PVG_BOARD ([^\r\n]+)',back)
    assert stats['g171_to_belt28']==['S23->S2B lift','S2B->T2B train','T2B->T2M lift','T2M->Mid stairs'],stats['g171_to_belt28']
    return stats
def sound():
    checks={'Start':'pa_welcome','belt28':'pa_bags','Wuzhou':'pa_path','S2_G171':'pa_gate','Porcelain':None}
    for key,expected in checks.items():
        content=finished(I/('Notice_'+key+'.log'))
        assert 'PVG_AMBIENCE PCM=17' in content
        items=re.findall(r'PVG_NOTICE (pa_\w+)',content)
        assert items==([expected] if expected else [])
    names=sorted(DATA.glob('S_*.wav'))
    assert len(names)==len(qa('Sounds'))==17
    for f in names:assert sha(f)==sha(ROOT/'Data/Passenger'/f.name)
    return dict(samples=len(names),notices=checks,narration='Windows SAPI desktop voices. Huihui and Zira.')
def screens():
    observations={}
    for d in ('WalkDay','WalkNight','WalkAmber'):
        txt=finished(R/d/'engine.log')
        assert 'PVG_SEQUENCE_DONE' in txt
        count=txt.count('PVG_SHOT ')
        assert count==len(list((R/d).glob('PVG_*.png')))
        observations[d]=count
    metrics={}
    for d in ('WalkMetrics','WalkMetricsFast'):
        txt=finished(R/d/'engine.log')
        records=[(int(s),int(f),float(x)) for s,f,x in re.findall(r'PVG_TIMING shot=(\d+) frames=(\d+) fps=(\S+)',txt)]
        assert len(records)==8 and all(f==77 for s,f,x in records)
        assert 'NVIDIA GeForce RTX 4070 Laptop GPU' in txt and 'ResX=1600' in txt and 'ResY=900' in txt
        metrics[d]=dict(min=min(r[2] for r in records),max=max(r[2] for r in records),shot_frames_fps=records)
    film=qa('Film')
    assert film['decode']==film['captions']=='ok' and sha(OUT/'漫游实录.mp4')==film['sha256']
    guide=qa('GuideBrowser')
    assert guide['pass'] and not guide['preview'] and guide['maptest'][2]==[] and len(guide['images'])==12
    for img,source in qa('GuideImages').items():
        assert (OUT/'画面'/(img+'.png')).is_file()
    return dict(fullhd=observations,performance=metrics,clip=film,guide=guide['maptest'][:2])
def collect(build):
    geometry=space()
    rails=routes(geometry)
    interactive=runtime('WalkPass')
    automatic=runtime('WalkPassAuto')
    assert interactive['directions']==automatic['directions']==geometry['directory']
    outside=finished(S/'test_WalkExterior.log')
    passed=len(re.findall(r'PVG_CHECK \S+ PASS',outside))
    assert 'PVG_CHECK_DONE failures=0' in outside and passed>=25
    return dict(space=geometry,scene=scene(),trips=rails,direct=interactive,automatic=automatic,exterior=passed,audio=sound(),
        views=screens(),build=building(build))
def body(result):
    a=result['space'];c=a['categories'];assets=result['scene'];view=result['views']
    r=result['trips'];pair=r['all'];train=r['train'];back=r['arrivals'];gates=r['gate_types']
    hand=result['direct'];auto=result['automatic'];clip=view['clip'];metrics=view['performance']
    hi=metrics['WalkMetrics'];lo=metrics['WalkMetricsFast']
    n=pair['origins'];public=a['directory']
    rows='\n'.join(f"| {k} | {gates[k+' domestic']} | {gates[k+' international']} |" for k in ['T1','T2','S1','S2'])
    return f"""# 浦东国际机场 · 旅客漫游核验记录

## 可以自己走一次的三条路线

1. **出发**　按 2 到 T2 的 24 号门。按 F3 输入 G171，按空格，再按 T。应经过国际出发区，乘国际捷运去 S2，上三层 G 区。右上角米数只显示当前步行段。
2. **回程**　到达 G171 后用 F3 搜索 BAG28，空格后按 T。应乘国际捷运回 T2，经 MF 国际到达下至二层，进入 28 号转盘所在的提取区。这里借两个地标演示行程，不表示现场航班或行李分配。
3. **厅内换层**　F3 输入 PORCELAIN，回车直达 D90 附近的展柜。再用 F3 输入 C77BABY 或粘贴 P1676，按空格和 T。应在 T2 从三层下到二层，无需去地下站台。到达后可走向长须鲸展或临窗排椅。

用 WASD 随时接回手动。漫游范围包括普通旅客和模拟持票旅客可见的公共空间。员工和设备用房、行李分拣后场以及无公开通行依据的部分只做墙体或关闭的界面，独立隐私隔间不可进入。该版本允许跨流程探索和往返。真实机场按现场标志、证件及工作人员的指引通行。

## 场景内容

记录来自旅客模型、导视清单及两种编辑器的重新打开结果。数字用于核对工程版本，不能当作现实机场的资产清单。来源和艺术推定见《空间依据》。

| 检查对象 | 场景记录 |
| --- | --- |
| 主体 | T1、T2、交通中心、S1、S2、两条捷运。共 {a['layers']} 个楼层区域，包含共用二层和地下站台。|
| 旅客目录 | {public:,} 个可检索位置，另有 {c['view']} 个取景位置。包含 {c['island']} 座值机岛、{c['door']} 个出发门、{c['gate']} 个登机口、{c['belt']} 个转盘、{c['wc']} 处卫生间入口。|
| 设施和导视 | {a['fixed']:,} 个静态室内预制件实例，{a['signs']:,} 条标识和屏面记录，{a['sign_sheets']} 张标牌图集。{a['seats']:,} 个落座候选点，与某时刻可坐的空位数不同。|
| 动态场景 | 全场登记 {a['actions']['walk']:,} 条旅客运动记录和 {a['actions']['bag']:,} 个移动行李实例，分区更新。人物及运营为简化模拟。|
| 通行 | 站姿视高 {a['eye']} 米，水平阻挡半径 {a['body']} 米。可行走平面合计约 {a['surface']:,.0f} 平方米，按不同楼层分别相加。|
| 换层 | {a['stations']['stairs']} 条扶梯、{a['stations']['lift']} 条电梯和 {a['stations']['train']} 条列车连接记录。双向分开计，车门分别计。单程捷运在场景中压缩为约 11 秒。|

模型中各区按楼层图与演示航班分组，统计包含远机位候机口。

| 区域 | 国内口 | 国际及地区口 |
| --- | ---: | ---: |
{rows}

## 连通性与行走

- **边界**　将模型的静态几何投影至各层通行高度，分别检查外壳、其他楼层、同层固定构件和室内预制件。四项检查均未记录占道冲突。动态旅客和自动门另按运行逻辑处理。{a['corrected']} 个站立点避开了相邻家具和围挡，最大调整 {a['max_change_m']:.2f} 米。
- **自由行走**　独立读回打包所用的行走轮廓和二进制寻路网格，比较全部 {a['coverage']['controller_edges']:,} 条角色边界。三角化在一条直边上增加了断点，两侧实际覆盖范围完全一致。把可走面和 {a['coverage']['obstacles']:,} 条阻挡记录逐层叠合，未发现占道交集。阻挡记录含墙、排队隔离、家具、就座者腿前的避让范围，和三维实例的计数口径不同。
- **全量选路**　{a['walk_cells']:,} 个行走三角形和 {a['links']:,} 条有向连接构成一个连通网络。编辑器以正式行走代码遍历 {n:,} × {n:,} 个组合，{pair['ok']:,} 个成功，0 个失败。含 {n:,} 个原地组合、取景位置和两个方向。逐段核对边界、换层落点及终点，其中 {pair['traversed']:,} 条另用角色位移函数走完整条折线。该测试不逐帧渲染。
- **换乘**　{train['local']:,} 个组合无需乘车，{train['direct']:,} 个乘一次，{train['between']:,} 个在两座卫星厅间按模型连接乘两次。未发现多余的捷运行程。厅内换层无需下到捷运站借道。
- **分区**　从默认入口检查全部 {c['gate']} 个登机口，再从出发门及值机岛检查 {r['entries']['journeys']:,} 条同航站区行程。回程测试从卫星厅相应登机口和到达廊道检查 {back['journeys']:,} 条路线，覆盖全部 {back['belts']} 个转盘。按模型分区检查国内与国际分流、乘车方向和换层出口，均通过。
- **打包后实测**　Win64 运行程序再次检查 {r['packaged']['ok']:,} 条路线及上述分区。两次带画面的控制器测试各连续到达 {auto['targets']} 个目标，逐段行走约 {hand['metres']/1000:.2f} 公里，自动跟随约 {auto['metres']/1000:.2f} 公里。测试加速执行，包含步行、搜索、切换楼层、乘车、落座、手动接管及高速接近外墙。{public:,} 个 P 编号均可在场景中定位。外景 {result['exterior']} 项检查通过。
- **使用限制**　这些结果衡量模型里的可达性与分区一致性。没有逐一人工走遍每个地砖位置，不能据此证明每个视角均无穿插、每条路均最短或现场允许同样通行。

## 声音、画面和性能

- 广播用本机 Windows SAPI 的 Huihui 和 Zira 朗读，未保存新音色。普通运行使用预制的中英文音频。环境音和音效含 Sound 生成素材。运行程序载入 {result['audio']['samples']} 段声音，模拟快速切换声音和广播通过。单独启动验证了值机、行李提取、五洲步道与登机口的相应提示，博物馆瓷器展柜处在测试窗口内没有插播。
- 离线指南使用桌面 1440 像素和窄屏 390 像素两种宽度检查，12 张实机画面均为 1920 × 1080。图上位置按场景坐标生成，不能作为现场地图使用。
- 分别采集白天、黄昏与夜间 {view['fullhd']['WalkDay']}、{view['fullhd']['WalkAmber']}、{view['fullhd']['WalkNight']} 张全高清画面。独立演示片共 {clip['shots']} 个镜头、{clip['duration']} 秒，已完整解码 {clip['frames']:,} 帧并回读每一条地点字幕。画面由引擎渲染，声音用同版环境音和广播另行混合。
- 使用 RTX 4070 Laptop GPU，在 1600 × 900 离屏渲染、关闭声音、固定 8 个视角，每处计时 77 帧。高画质下各处平均帧率约 {hi['min']:.1f} 至 {hi['max']:.1f}，流畅模式约 {lo['min']:.1f} 至 {lo['max']:.1f}。这些是同场景固定视角样本，完整漫游中的加载和显卡功耗会影响实际表现。F 键可切换画质。

## 可编辑工程复核

UE 与 Blender 重新打开后均识别出 {assets['meshes']:,} 个使用中的网格和 {assets['objects']:,} 个放置记录，全场导入摘要相同。Blender 保存 {assets['cams']} 个机位，内嵌 {assets['embedded']} 张图。Blender 统计 {assets['blender']:,} 个三角面，UE 的 LOD0 为 {assets['ue0']:,} 个。差异沿用原有机坪 Aprons/Service_pads 网格，UE 导入时去掉两个退化三角面。该项与室内几何无关。

完整工程的 Survey/Inside/Evidence.json 保存测试摘要和关键文件 SHA-256。Survey/ue_reopen.json 及 Survey/blender_reopen.json 保存导入后的复核数字。两份压缩包内各有 SHA256SUMS.txt。手工编辑或重建后，记录所对应的文件版本会变化。
"""
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--build',default='WalkJourney')
    obj=collect(p.parse_args().build)
    text=body(obj)
    (I/'Evidence.json').write_text(json.dumps(obj,ensure_ascii=False,indent=2),'utf8')
    (OUT/'核验记录.md').write_text(text,'utf8')
    print(obj['trips'])
    print('Report verified and written.')
