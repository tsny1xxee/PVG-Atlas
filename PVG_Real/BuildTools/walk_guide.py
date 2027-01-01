"""Generate an offline, searchable companion to the packaged UE passenger scene."""
import argparse, base64, json, re, struct
from shapely.geometry import LinearRing
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'Walk'
SCENES=[
 ('t1','Start','T1　出发大厅','沿 7 号门往里走，抬头看方形天窗与蓝色吊顶。看深蓝色标识寻找值机岛。','1'),
 ('T1扶梯','APMT1','T1　国内捷运入口','在 T1 出发厅按 F4 自动前往 S1。想自己走，按 Shift + F4 从这块吊牌前开始，再按 T 接管，面向下行梯往前走。','APMT1'),
 ('扶梯下行','APMT1','从三层下到 B1','沿带绿灯的梯道下行。扶梯会带你穿过楼板，到底后顺着蓝色指引去往站台。按住 Shift 可加速，松开恢复。','APMT1'),
 ('T1站厅','APMT1B','T1　地下一层','下梯后可以在 B1 站厅自由行走，去问讯处、航显和饮水点看看。过了站厅就能见到两侧的站台门。','APMT1B'),
 ('T1问讯','APMT1INFO','T1　站厅问讯处','问讯台和饮水点分列站厅两侧。按 F3 输入 APMT1WATER，按空格，再按 T，能走到对面的饮水点。','APMT1INFO'),
 ('T1饮水','APMT1WATER','T1　站厅饮水点','这里能看到饮水机、候车座椅和站厅内的旅客。回到过道，依照蓝色西线标识就能看到两侧的站台门。','APMT1WATER'),
 ('西线站台门','TrainT1','西线　站台候车','走近打开的站台门，出现乘车提示后按 E。跟随自动引导时会自行上车。国内和国际及地区各有两节车厢。','APM'),
 ('西线车厢','TrainT1','西线　前往 S1','透过车窗看列车驶入隧道，拖动鼠标环顾。车程在模型中约为 56 秒，按住 Shift 可缩短到约 14 秒。到站后等车门打开。','APM'),
 ('S1站厅','APMS1B','S1　抵达卫星厅','站台上“开往 T1”的吊牌指示返程方向。下车后请找 H 区的上行扶梯，或按 T 恢复自动步行。','APMS1B'),
 ('S1出站','APMS1H','S1　国内候机区','下车后从 B1 乘上行扶梯，抵达 S1 二层 H 区。按 F3 搜索 S1T1，按空格再按 T，原路乘捷运回 T1。','APMS1H'),
 ('T1国际入口','APMT1I','T1　国际及地区','体验另一条出发流程时可按 F6。从 T1 进入国际及地区捷运站厅，乘西线到 S1，再上三层 G 区。','APMT1I'),
 ('t2','EastStart','T2　出发大厅','从 24 号门望向问讯台。跟着弧形木纹吊顶和白色斜撑，走进值机区。','2'),
 ('T2扶梯','APMT2','T2　国内捷运入口','从二层乘下行扶梯或旁边的电梯前往 B1。用 Shift + F5 可从这一组扶梯开始，按 T 自己控制。','APMT2'),
 ('东线扶梯','APMT2','东线　下到 B1','金色灯带沿着扶梯一直延伸到 B1。上行和下行是独立的梯道，选择有绿灯的入口。','APMT2'),
 ('T2站厅','APMT2B','T2　东线站厅','按 F5 从 24 号门出发，跟随金色标识，经二层的国内捷运入口下到 B1，再乘车去 S2。按 F7 走国际及地区路线。','APMT2B'),
 ('T2问讯','APMT2INFO','T2　站厅问讯处','站厅边上的问讯台有两个问号灯箱。旁边有航显，沿金色方向线找到站台。','APMT2INFO'),
 ('东线站台门','TrainT2Intl','东线　国际及地区站台','走近开着的车门，看到 S2 乘车提示时按 E。车次和站台门号为场景示意。','APM'),
 ('rail','TrainT2Intl','东线　前往 S2','东线车厢以金色扶手和座椅作区分。想从 T2 出发去 G171，按 2 后用 F3 搜索 G171，按空格再按 T。','APM'),
 ('S2站厅','APMS2B','S2　地下一层','下车后看扶梯上方的吊牌。要回主楼，走近 T2 方向的列车。如果要去候机区，请乘上行扶梯。','APMS2B'),
 ('S2出站','APMS2H','S2　国内候机区','从下车位置沿着到达标识上楼。国内前往 H 区，国际及地区前往 G 区。要在 S2 自己找下行扶梯，可以搜索 APMS2。','APMS2H'),
 ('S2国际出站','APMS2G','S2　国际及地区','从国际及地区站厅上楼到 G 区。要找回程线路，可按 F3 输入 APMT2I，按空格后再按 T。','APMS2G'),
 ('whale','Whale','C75　长须鲸展','走到骨架下，再沿着脊柱方向看向候机长廊。继续去 C77，可找亲子空间与运动体验点。','8'),
 ('window','SitT2','C77　临窗座席','面对空座按 E 坐下。转动鼠标看廊桥、牵引车与机坪，再按一次 E 起身。','SITT2'),
 ('family','C77baby','C77　亲子空间','从入口看向照护与家庭等候区。七巧板软垫旁是休憩区，独立护理隔间不开放。','BABY'),
 ('porcelain','Museum','D90　机场博物馆','穿过深色展墙与红色展柜之间的走道。本版以原创瓷器模拟一场轮展。','MUSEUM'),
 ('s1','S1heart','S1　蓝色中庭','沿玻璃栏板绕行，观察多层中庭。向下经过 H 区，向上回到 G 区。','3'),
 ('s2','S2heart','S2　金色中庭','中庭周围连接商业区与候机臂。可试走到 G171 的临窗座席，按 L 切换光照。','4'),
 ('belt','belt28','T2　行李提取','循行李提取标识走向 28 号转盘。航显与转盘使用同一套示例班次。','BAG28'),
 ('hub','Aviation','五洲北路　航空展示','从交通中心走入五洲北路，找到 C919 和 ARJ21 缩尺模型，再经商业街去五洲中路。','C919'),
 ('night','S2_G171','G171　夜间候机','从登机口慢慢走向玻璃幕墙。按 L 轮换时段，按 F8 藏起界面。','G171')]
OUTDOORS=[
 ('跑道','跑道中心线','按 Shift + B 直接站到跑道上。重复按键轮换五条跑道。按 W 开始走，按空格跳起。','Shift + B'),
 ('滑行道','沿滑行道行走','从跑道边缘走向滑行道，或在全场地图放大后，按住 Shift 单击滑行道。按住 Ctrl 可以慢走。','M · Shift + 单击'),
 ('停机坪','机坪与廊桥','在 M 的全场图上找到航站楼外侧的停机坪，按住 Shift 单击。若头顶有廊桥，可先飞到下方，再按 V 落地。','V · 原地下落'),
 ('草地','道肩与草地','走过铺装道面和道肩，接着走上草地。空格起跳，落地后才可再次起跳。','空格 · 跳跃'),
 ('楼前道路','T1 三层出发车道','按 1 回到 T1 出发厅。转身对准 7 号门，走过两道自动门和人行道。沿路可看到出发门号。','1 · T1 出发'),
 ('高架','高架桥面','在全场地图上选中高架，按住 Shift 单击。落地后按 V 原地起飞，鼠标可调整方向。','M · 全场地图'),
 ('桥下','桥下道路','在飞行中用 Q 降低高度。进入桥下后按 V 关闭飞行，人物会落到当前位置下方的道路上。','Q · 降低高度'),
 ('T1屋顶','航站楼屋顶','默认穿墙飞行开启。按 V 起飞，按住 E 向上穿过航站楼。到屋顶上方松开方向键，再按 V 下落。','V · E · V'),
 ('S1屋顶','卫星厅屋顶','从 S1 起飞，飞到屋顶上方按 V。走到没有栏杆的边缘会自然落下。在空中按 V 也能重新起飞。','3 · S1 中庭'),
 ('夜间机坪','夜间机坪','按 L 轮换日间、黄昏和夜间，或在 Esc 设置中调整时刻。F8 隐藏界面，F9 拍摄画面。','L · 时段')]
TOURS=[
 ('西线','T1 → S1',['T1 出发','扶梯入口','下行','T1 站厅','问讯处','饮水点','候车','车厢','S1 站厅','H 区','国际入口']),
 ('东线','T2 → S2',['T2 出发','扶梯入口','下行','T2 站厅','问讯处','候车','车厢','S2 站厅','H 区','G 区']),
 ('室外步行','全场',['跑道','滑行道','停机坪','草地','楼前','高架','桥下','T1 屋顶','S1 屋顶','夜间']),
 ('厅内漫游','旅客区',['鲸骨展','候机座席','亲子空间','博物馆','S1 中庭','S2 中庭','行李厅','五洲北路','夜间'])]
GROUPS={'arrival':'到达','arrivegate':'到达','baggage':'行李服务','belt':'行李转盘','care':'关爱与医护','desk':'服务柜台','door':'出发门','eat':'餐饮','exit':'到达出口','gate':'登机口','island':'值机岛','landmark':'特色地标','process':'出发流程','rest':'座席','service':'服务设施','shop':'购物','start':'出发大厅','train':'旅客捷运','transfer':'换层与中转','transit':'交通换乘','wc':'卫生间'}
def short(s):
    k=s['id'];typ=s['type']
    if k.startswith('APM'):return k
    if typ=='belt':return 'BAG'+k[4:]
    if typ=='gate':return k.split('_')[-1]
    if typ=='wc':return 'WC'
    if typ=='eat':return 'FOOD'
    if typ=='shop':return 'SHOP'
    if typ=='train':return 'APM'
    if 'amenity' in k:return ''
    return re.sub(r'[^A-Za-z0-9]','',k).upper()
def passenger_paths(loops):
    # Presentation coordinates rounded to a decimetre. The game retains its
    # original collision data. Only areas already visible to passengers appear.
    output=bytearray()
    for path in loops:
        ring=LinearRing(list(zip(path[::2],path[1::2]))).simplify(.12,preserve_topology=True)
        pts=list(ring.coords)[:-1]
        assert len(pts)<65536
        if len(pts)<3:continue
        output.extend(struct.pack('<H',len(pts)))
        for x,y in pts:output.extend(struct.pack('<hh',round(x*10),round(y*10)))
    return base64.b64encode(output).decode('ascii')
def data():
    d=json.loads((ROOT/'PVGAtlas/Content/PassengerData/PVG_Walk.json').read_bytes())
    sp={s['id']:s for s in d['spots'] if s['type']!='view'}
    locations=[]
    for s in sp.values():
        level=s['level'];building=level[:2];x,y=s['p']
        if level=='Mid':building='T1' if x<-102 else 'T2' if x>353 else '交通中心'
        tag=building+' '+('2F' if level=='Mid' else 'MF' if level.endswith('M') else 'B1' if level.endswith('B') else level[-1]+'F')
        locations.append(['P'+str(s['shot']),s['title'],level,round(x,1),round(y,1),tag,GROUPS[s['type']],short(s)])
    planes={s['id']:[s['title'],[[round(v,2) for v in path] for path in s['outer']],s['bounds'],passenger_paths(s['loops'])] for s in d['floors']}
    sequence=[[key,'P'+str(sp[k]['shot']),title,blurb,call] for key,k,title,blurb,call in SCENES]
    assert len(set(r[0] for r in locations))==len(locations)==len(sp)
    sequence[21:21]=[[src,'',title,blurb,key] for src,title,blurb,key in OUTDOORS]
    assert sum(len(t[2]) for t in TOURS)==len(sequence)
    assert [sequence[n][0] for n in (0,11,21,31)]==['t1','t2','跑道','whale']
    return dict(scenes=sequence,places=locations,planes=planes,tours=TOURS)
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--preview',action='store_true')
    ap.add_argument('--plus',action='store_true')
    ap.add_argument('--edition',choices=('WalkGround','WalkMetro','WalkBoard'))
    args=ap.parse_args()
    out=OUT if OUT.exists() or not (ROOT/'画面').exists() else ROOT
    if args.plus:out=ROOT/'WalkPlus' if (ROOT/'WalkPlus').is_dir() or not (ROOT/'画面').is_dir() else ROOT
    if args.edition:out=ROOT/args.edition if (ROOT/args.edition).is_dir() or not (ROOT/'画面').is_dir() else ROOT
    out.mkdir(exist_ok=True)
    template=Path(__file__).with_name('walk_guide.html').read_text('utf8')
    obj=data()
    if args.edition=='WalkBoard':
        from board_guide import enhance
        template=enhance(obj,template)
    for name in [s[0] for s in obj['scenes']]+list(obj.get('nightViews',{}).values()):
        f=out/'画面'/(name+'.png')
        if not args.preview:assert f.is_file() and f.stat().st_size>200000,f
    body=template.replace('/*SCENE_DATA*/',json.dumps(obj,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c'))
    (out/'漫游指南.html').write_text(body,'utf8')
    print('Guide:',len(obj['places']),'public destinations,',len(obj['planes']),'floor groups,',len(obj['scenes']),'images')
if __name__=='__main__':main()
