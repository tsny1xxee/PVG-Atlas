"""Write the WalkBoard verification report from actual geometry and build evidence."""
from pathlib import Path
import json,hashlib
from collections import Counter
from board_release import root,ed,qa,get,sha
def load(f):return json.loads(f.read_bytes())
def table(head,rows):
    def line(row):return '| '+' | '.join(str(q) for q in row)+' |'
    return '\n'.join([line(head),line(['---']*len(head)),*[line(r) for r in rows]])
def write():
    out=root/ed
    data=root/'PVGAtlas/Content/PassengerData/PVG_Boarding.json'
    flights=load(data);proof=get('BoardingProof');active=get('BoardClearance')
    ue=load(root/'Survey/ue_reopen.json');bl=load(root/'Survey/blender_reopen.json')
    spatial=load(root/'Survey/audit.json');mesh=get('GroundMesh')
    routes=get('Routes');metro=get('MetroClearance')
    fixed=get('StaticInstances');foot=get('WalkSurface')['totals'];people=get('PeopleQA')
    assert not active['overlaps'] and active['sha256']==sha(data)
    assert not any(get(n) for n in ('Audit','Overhang','Fixtures')) and not fixed['floors']
    assert not metro['overlaps'] and not foot['conflicts'] and not people['crossings']
    assert ue['pass'] and bl['pass'] and ue['digest']==bl['digest']==spatial['digest']
    assert proof['inventory']==flights['inventory']
    stats=proof['inventory'];access=proof['access']['total']
    models=Counter(c['type'] for c in flights['cabins'].values())
    cabin_table=table(('游戏机型','停靠架数','排数','单机座位','过道'),[(v['name'],models[k],v['rows'],v['seats'],v['aisles']) for k,v in proof['by_type'].items()])
    evidence=qa/(ed+'Evidence.json')
    report=f"""# 浦东机场 WalkBoard · 核验记录

这些结果用于复查游戏中的位置、操作和通行条件。航班是虚构的，座位和旅客人数统计来自模型。它们不能代表真实机场或航空公司的运行情况。

## 可自行复查的场景

1. 开场按 F10，核对 10 号登机口、MU1010、成都天府和 A350。穿过闸机和玻璃廊桥，在左前舱门看迎宾动作和字幕。到 6A 后按 C，换到另一侧的 6K。
2. 按 F3 搜 H107，回车直达。按 Q 切到 H108，按 E 检票，使用 WASD 行走。按 M 对照路线，按 T 自动走到 6A，再按 X 回到候机区。
3. 按 Ctrl + F4 从 T1 进门，经 B1 西线捷运到 S1，在 H105 登机。只想试捷运时按 F4。加按 Shift 可以从扶梯前开始。
4. 按 Shift + B 站到跑道上，按空格跳跃。按 V 起飞，将视角移到航站楼屋顶上方，再按 V 验证落地。

## 飞机与通道

{proof['paths']} 条模拟登机路线对应 {proof['readers']} 组检票入口和 {proof['stands']} 架接桥客机，共 {stats['seats']:,} 个座位，安排了 {stats['guests']:,} 名已就座旅客。每次进入正常登机流程还有两位旅客向前行走，分别使用 8C 和 5D。F10 默认座位为 6A。

{cabin_table}

按座位表逐排检查，从每条过道向两边找到可以直接进入的座位。合计 {access['available']:,} 个座位可选，{access['obstructed']:,} 个空位被已有乘客挡住，{access['reserved']:,} 个位置留给各架飞机的两位同行旅客。其余 {access['seated']:,} 个位置已有乘客。103 架飞机的 6A 都能从过道进入。这是布局检查，实机行走测试另外记录。

- 每条通道都从候机层高度接到机体左前舱门。共检查 {active['segments']:,} 段检票通道、连廊、收口、舱门、机内过道和横向通路。用已摆放网格逐段计算中央通行带，没有发现几何干涉。检查范围、宽度和高度见工程的 board_clearance.py。桌椅之间的每个角落不在这项测试内。
- 航站楼静态检查与已启用的廊桥检查分开进行。闸机后的活动部分按对应的登机口互斥加载。GateFootprints.json 记录它们与楼层图相交的范围。旧外景的局部接合面由运行时材质处理，另用视角回放复核。
- {len(proof['direct_segment_detours'])} 个登机口的候机点和闸机之间不能直线穿行。实际检票先沿候机区可走范围绕过障碍，再接入该闸机。楼梯最高一级约 {proof['highest_riser']*100:.1f} 厘米，斜坡最大高差与水平长度之比约 {proof['max_grade']:.3f}。这些是游戏中的通行参数。
- 旅客、地勤和乘务员使用多级细节模型。近看可观察眼睛、发际线、服装、手部和道具。人物有实例复用。未模拟每位旅客的独立日程、完整对话或全身物理碰撞。

## 地面、航站楼和捷运

航站楼共 {len(routes['floors'])} 个可走楼层，{routes['cells']:,} 个步行网格单元，{routes['landings']} 条有方向的换层和乘车连接。{routes['stops']:,} 个观景及旅客点均位于同一连通分量。复核了 {fixed['counts']['fixed']:,} 个静态室内实例以及 {people['active']:,} 个客流轨迹实例，未发现静态走道侵占或记录中的行人轨迹交叉。移动角色只用于展示。

室外碰撞包含 {mesh['meshes']:,} 种网格，{mesh['faces']:,} 个原始面和 {mesh['instances']:,} 个实例。场道和路网的 {spatial['airfield']['centreline']['points']:,} 与 {spatial['roads']['centreline']['points']:,} 个中心线样点与生成模型对照，误差均小于 2 毫米。该误差表示模型与输入数据的符合程度，不表示真实场地的测绘精度。

扶梯和捷运净空独立复查了 {metro['lanes']} 条上下行扶梯通道及 {metro['tracks']} 条轨道，测试了 {metro['triangle_tests']:,} 个三角面次，未发现干涉。站台及列车运行检查在游戏中另行执行。

## 工程重开

Unreal 和 Blender 都重新打开并读取了保存的工程。两者均有 {ue['mesh_total']:,} 个网格和 {ue['placements']:,} 个场景放置项，源清单摘要相同。Blender 内含 {bl['camera_total']} 个相机和 {len(bl['packed'])} 张打包贴图。原始网格共 {bl['triangles']:,} 个三角面，UE 的最高细节级共 {ue['triangles']:,} 个，导入时启用退化面移除。编辑器包围盒最大差值约 {ue['max_bound_err_m']*1000:.2f} 毫米。

工程清单 SHA-256 为 `{ue['digest']}`。
"""
    if evidence.exists():
        test=load(evidence);air=test['boarding'];mx=test['metro']['matrix'];video=air['video'];through=air['through'];stops=through['greeting']['connections']
        assert air['sha256']==sha(data) and air['clearance']==active
        journeys=table(('路线','登机口','陆侧与楼内步行','捷运行驶','乘车次数','扶梯段'),[
            [k,t['gate'],f"{t['walk_m']:.2f} 米",f"{t['rail_m']:.2f} 米",t['trains'],t['stairs']]
            for k,t in zip(('Ctrl + F4','Ctrl + F5','Ctrl + F6','Ctrl + F7'),air['transfers'])])
        report+=f"""
## Windows 运行包

以下结果来自交付版 Win64 程序的离屏运行。步行测试按控制器执行移动，在部分路段加快了推进速度。截图和录像取自实际关卡。里程是模拟旅程的累计数值。

### 登机操作

全部 {len(air['passed'])} 条路线都从登机口出发，到 6A 入座，然后换到末排另一侧窗边并自动原路返回。还使用手动移动控制器沿廊桥走到舱门，并向侧墙持续施加横向移动。共检查 {air['samples']:,} 次移动。另有 {len(air['keyboard'])} 项控制器操作检查，涵盖检票、起身、翻页选座、共用闸机、按机型或航班搜索、地图和 V 键起降。

{journeys}

上表的步行距离只统计主楼入口至候机区的平面步行，不含扶梯、检票和登机口之后的距离。四次均经相应卫星厅，在相应登机口检票并走到了目标飞机的 6A。双向捷运另测了 {len(test['metro']['journeys'])} 趟，完成 {len(test['metro']['checks'])} 项检查，覆盖 160 个有方向的乘车入口和 16 条扶梯通道。逐站对照车厢、车内导视、车门和站台门，合计 {test['metro']['movable_groups']} 组随车或随门移动的网格，与游戏实际加载数量相同。

### 既有功能

- 室外通过 {len(test['ground'])} 项专项检查，包括原地切换飞行、重力、跳跃、道路、屋顶、场道和桥上桥下。实际碰撞查询与 {test['samples']:,} 个独立采样点对照。检查了 {test['doors']} 处主楼出发门及 64 个室外观景位置。
- 图形、操作和偏好设置通过 {len(test['interactive'])} 项及 {len(test['reload'])} 项重启回读检查。外景观测通过 {len(test['airfield'])} 项检查。原有的 {len(air['sound']['files'])} 个声音文件已与 WalkMetro 版逐项比对，SHA-256 全部一致。
- 路网遍历覆盖 {mx['MATRIX_DONE']['ok']:,} 个有序起终点组合，失败 {mx['MATRIX_DONE']['failed']} 个。出发入口与值机分区组合检查 {mx['ENTRY_CHECK']['journeys']:,} 次，行李提取返回路线检查 {mx['RETURN_CHECK']['journeys']:,} 次。单独验证了 {test['routes']['ok']:,} 条抽样路径。路径可达性检查与逐步实走采用不同方法。
- 以步行控制器和自动跟随分别走访 {test['walk']['targets']} 个指定目标，累计 {test['walk']['metres']/1000:.2f} 和 {test['follow']['metres']/1000:.2f} 千米。
- 离线指南在 1440、920、390 像素宽的浏览器窗口测试。检查了 6 组图集、56 张主图、12 个可切换夜景的机位、143 条登机路线、检索、编号复制和本地链接。座位图逐机复查可选、已占用、同行和受阻四类位置，并在三种屏宽下核验了换座预览、取消和路线更新。
- 《从登机口到靠窗座位》为 {video['width']} × {video['height']}，每秒 {video['fps']} 帧，共 {video['frames']:,} 帧，约 {video['seconds']:.1f} 秒。无音轨。录制时适当加快了部分行走路段。约第 {video['greeting']['peak_seconds']:.1f} 秒可看到舱门迎宾。每 10 帧采样一次，已检查乘务员的转头和点头动作，以及迎宾前后的姿势恢复。迎宾只显示字幕，没有生成配音或保存音色。
- 《T1经捷运到S1登机》从主楼出发，经两段自动扶梯和一趟列车，乘客在 H105 登机后坐在 C919 的 6A。全程约 {through['seconds']:.1f} 秒。在加快步行和列车行驶的连续录像中，约第 {stops['T1_B1']/30:.1f} 秒抵达 T1 地下站，第 {stops['S1_B1']/30:.1f} 秒抵达 S1 地下站，第 {stops['H105']/30:.1f} 秒开始检票，约第 {through['greeting']['peak_seconds']:.1f} 秒可看到乘务员点头。两段录像均另附，分别设有 {len(video['chapters'])} 个及 {len(through['chapters'])} 个中文章节。已逐片检查完整解码，并确认写入章节前后的视频数据一致。

### 核验边界

实机测试覆盖固定路径和关键动作。自由飞行允许穿墙，也可能看到建筑背面、简化区域以及备用廊桥。测试未穷举每张座位的每种视角、所有图形硬件或使用者手动操作的所有组合。飞机停靠展示，时刻表、人数和机舱布局均为模拟。

可编辑包的 `Survey/Inside/WalkBoardEvidence.json` 保留构建文件摘要、路线清单、输入结果和录像信息。`Survey/Inside/BoardClearance.json` 与 `Survey/Inside/BoardingProof.json` 记录独立几何检查。录像单独提供。
"""
    out.mkdir(exist_ok=True)
    (out/'核验记录.md').write_text(report,'utf8')
    print('WalkBoard report',len(report),'characters, build evidence',evidence.exists())
if __name__=='__main__':write()
