"""The WalkBoard section of the offline directory. Render and search real game records."""
import json,math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
NIGHT={'登机口':5000,'检票':5001,'连廊':5003,'廊桥':5005,'舱门':5006,'乘务员':5014,'客舱':5009,
       '靠窗':5051,'卫星厅登机':5060,'乘务员侧面':5054,'地勤':6075,'耳机':6083}
def night_name(name):return '夜间'+('舷窗' if name=='靠窗' else name)
BOARD=[
 ('登机口','10','T1　10 号登机口','第一次按 F10 会从这里自动登机。想自己走，可以先按 Shift + F10，在闸机前按 E 检票。','检票前'),
 ('检票','10','核验登机牌','确认右上角的航班信息。闸门打开后，按 W 穿过登机通道，跟上前面的旅客。','闸机'),
 ('连廊','10','沿连廊下行','沿扶手和脚下的引导灯下楼。按住 Shift 走得更快，自动行走时按 WASD 可接管。','连廊'),
 ('廊桥','10','从玻璃廊桥看机坪','隔着玻璃能看到停靠的飞机和地面保障车辆。前方有转弯，跟着地面箭头走到舱门。','廊桥'),
 ('舱门','10','穿过前舱门','通过防风折棚后进入飞机。脚下的接缝连接廊桥和客舱地板。','舱门'),
 ('乘务员','10','乘务员迎宾','走近时，乘务员会转向你并点头。迎宾内容通过字幕显示。按住鼠标右键可以观察眼神和面部细节。','迎宾'),
 ('客舱','10','沿过道寻找座位','抬头看行李架下的排号。在第 6 排按 E 坐下，也可以按 Q 在同一侧可到达的空位间切换。','客舱'),
 ('选座','10','换到另一侧的窗边','按 C 打开选座图。单击空位，或用方向键选择后按回车。人物会先起身，走到正确的过道再入座。','选座'),
 ('靠窗','H105','S1　从 C919 看向窗外','按 Ctrl + F4 从 T1 经扶梯、捷运和 S1 的 H105 直至靠窗座位。只看登机可用 F3 搜 H105，回车后按 T。','靠窗'),
 ('卫星厅登机','G171','S2　捷运接登机','按 Ctrl + F7 从 T2 出发，乘国际及地区捷运到 S2，前往 G171 登机。途中按 T 能切回手动，按住 Shift 可加快行程。','S2 登机')]
PEOPLE=[
 ('候机旅客','旅客的神态','旅客会眨眼、转头和变换重心。注意眉形、鼻梁、下颌与眼镜的差别。','面部'),
 ('阅读','候机中的片刻','看书的旅客会低头，手指沿着封面和书脊弯曲。留意衣袖与手腕的衔接。','阅读'),
 ('耳机','戴耳机的旅客','头戴式耳机由头梁、耳垫和外壳组成，发型会随人物变化。','耳机'),
 ('咖啡','出发前的一杯咖啡','纸杯上的隔热套和杯盖都有厚度。握杯时，一侧拇指和四指环在杯壁两边。','咖啡'),
 ('地勤','停机坪上的地勤','反光背心、降噪耳罩、对讲机和指挥棒是辨认地勤人员的线索。用 V 飞行能看到更多机坪细节。','机坪'),
 ('乘务员侧面','制服与头发','留意头发分缝、围巾、领口和别在胸前的徽章。两个乘务员造型会出现在不同飞机上。','制服')]
def enhance(obj,template):
    db=json.loads((ROOT/'PVGAtlas/Content/PassengerData/PVG_Boarding.json').read_bytes())
    routes={};bygate={}
    for g in db['paths']:
        ref='P'+str(g['shot']);bygate[g['key']]=ref
        flight=db['cabins'][g['stand']];info=db['types'][flight['type']]
        yaw=math.radians(flight['yaw']);a,b=math.sin(yaw),math.cos(yaw)
        def pos(x,s):
            return [round(flight['nose'][0]+x*b-s*a,2),round(flight['nose'][1]-x*a-s*b,2)]
        axle=info['aisles'][0]
        last=info['rows'][5]
        line=[[round(x,2),round(y,2)] for x,y,*_ in g['nodes']]
        line.extend([pos(axle,info['cross'][0][0]),pos(axle,last['s']),pos(last['x'][0],last['s'])])
        routes[ref]=dict(flight=g['flight'],dest=g['city'],code=g['iata'],clock=g['time'],plane=info['name'],
                          model=info['type'],line=line,body=[pos(0,0),pos(0,info['length'])],r=info['r'])
    assert len(routes)==143
    obj['schedule']=routes
    obj['nightViews']={k:night_name(k) for k in NIGHT}
    sequence=[[nm,bygate[key],title,body,key] for nm,key,title,body,_ in BOARD]
    sequence.extend([[nm,'',title,body,'场景人物'] for nm,title,body,_ in PEOPLE])
    obj['scenes']=sequence+obj['scenes']
    obj['tours']=[['登机体验','登机口 → 客舱',[r[-1] for r in BOARD]],['人物近景','旅客与工作人员',[r[-1] for r in PEOPLE]],*obj['tours']]
    def put(s,t):
        nonlocal template
        assert s in template,s[:40]
        template=template.replace(s,t,1)
    def section(a,b,s):
        nonlocal template
        i=template.index(a);j=template.index(b,i+len(a));template=template[:i]+s+template[j:]
    put('旅客捷运与全场漫游','登机、捷运与全场漫游')
    section('<h1>','<div id="tours"',"""<h1>从登机口走进客舱</h1></div><p>打开 <b>PVGAtlas.exe</b>，按 <b>F10</b> 从 T1 的 10 号登机口出发。检票、通过廊桥、走进客舱后，会在 6A 靠窗入座。下方可查 143 个开放登机口和对应的模拟航班。</p></div>
""")
    section('<article><h3><span class="no">01','<section id="catalogue"',"""<article><h3><span class="no">01</span>自己登机</h3><p>按 <kbd>Shift</kbd> + <kbd>F10</kbd> 停在闸机前。按 <kbd>E</kbd> 检票，用 <kbd>WASD</kbd> 行走。需要带路时按 <kbd>T</kbd>。</p></article>
<article><h3><span class="no">02</span>坐到窗边</h3><p>按 <kbd>C</kbd> 选座，单击可用座位。坐下后用鼠标看窗外，按 <kbd>E</kbd> 起身。按 <kbd>X</kbd> 原路返回。</p></article>
<article><h3><span class="no">03</span>经捷运去卫星厅</h3><p>按 <kbd>Ctrl + F4</kbd> 从 T1 进门，下到 B1 乘捷运，经 S1 的 <b>H105</b> 登机。按 <kbd>T</kbd> 可接管或继续。</p></article>
</div>
""")
    put('搜索中文名称、登机口或编号，如 母婴室、G171、BAG28','查地点、航班或机型，如 BOARD、MU1010、C919')
    put('<p><b>西线</b>',"""<p><b>登机</b><kbd>F10</kbd> 轮换七个示例登机口　<kbd>Shift + F10</kbd> 手动检票</p>
<p><b>全程</b><kbd>Ctrl + F4</kbd> 经 S1 到 H105　<kbd>Ctrl + F5</kbd> 经 S2 到 H183　<kbd>Ctrl + F6 / F7</kbd> 经国际及地区捷运到 G119 / G171</p>
<p><b>查航班</b><kbd>F3</kbd> 输入 BOARD、登机口或模拟航班号　<kbd>Q</kbd> 在 H107、H108 共用闸机切换航班</p>
<p><b>选座</b><kbd>C</kbd> 查看座位图　<kbd>Q</kbd> 换本排空位　<kbd>E</kbd> 坐下或起身</p>
<p><b>返回</b><kbd>X</kbd> 沿廊桥步行返回　<kbd>R</kbd> 回到登机口</p>
<p><b>西线</b>""")
    put('</style>',"""@media(max-width:1130px){.tours{display:grid;grid-template-columns:repeat(3,minmax(0,1fr))}.tours button{padding:9px 4px}.tours span{display:block;margin:3px 0 0}}
@media(max-width:740px){.tours span{display:none}.tours button{font-size:13px}}
</style>""")
    put('const {places,planes,scenes,tours}', 'const {places,planes,scenes,tours,schedule,nightViews}')
    put('<div class="scene"><a id="photo"', '<div class="scene"><div class="frame"><a id="photo"')
    put('↗</span></a><div class="copy">', '↗</span></a><button type="button" id="switchLight" hidden>看夜景</button></div><div class="copy">')
    put('</style>',""" .frame{position:relative;min-width:0;align-self:center}
#switchLight{position:absolute;top:16px;left:16px;font-size:13px;font-weight:600;display:inline-flex;align-items:center;gap:7px;border:1px solid #ffffff65;border-radius:6px;background:#062335e8;color:white;padding:6px 12px;box-shadow:0 2px 6px #061a2433}
#switchLight[hidden]{display:none}#switchLight:hover,#switchLight:focus-visible{background:#075653}
#switchLight::before{content:'';border-radius:50%;width:11px;height:11px;box-shadow:inset 4px -2px #ffdb79}
#switchLight[data-mode=night]::before{background:#ffdb79}
@media(max-width:740px){#switchLight{top:10px;left:10px}.open{top:10px;right:10px}}
</style>""")
    put("$('photo').href=$('hero').src;", "$('photo').href=$('hero').getAttribute('src');")
    put('function setScene(i){',"""let nightMode=false;
$('switchLight').onclick=()=>{nightMode=!nightMode;setScene(scene)};
function setScene(i){""")
    put(" $('hero').alt=title+' · 运行包画面';$('hero').src='画面/'+src+'.png';", """ const dark=nightMode&&!!nightViews[src],switcher=$('switchLight');
 switcher.hidden=!nightViews[src];switcher.dataset.mode=dark?'night':'day';
 switcher.textContent=dark?'看日景':'看夜景';switcher.setAttribute('aria-label',title+' · '+switcher.textContent);
 $('hero').alt=title+(dark?' · 夜间':'')+' · 运行包画面';$('hero').src='画面/'+(dark?nightViews[src]:src)+'.png';""")
    put("['T1S1','T2S2','APMT1','APMT1B'", "['BOARD','MU1010','C919','H105','T1S1','T2S2','APMT1','APMT1B'")
    put('const terms=[index[i][0],index[i][1],index[i][5],index[i][6],index[i][7]];',"""const terms=[index[i][0],index[i][1],index[i][5],index[i][6],index[i][7]];
    const air=schedule[p[0]];
    if(air)terms.push('BOARDING','登机中','廊桥',air.flight,air.dest,air.code,air.model,cn(air.plane),cn(air.plane).replaceAll('-',''));""")
    put("node('span',p[1],'name')","node('span',schedule[p[0]]?p[7]+'　'+schedule[p[0]].flight+' · '+schedule[p[0]].code:p[1],'name')")
    put(" locate(false);\n}", """ const fl=schedule[p[0]];
 if(fl){
   $('location').textContent=p[7]+'　'+fl.flight+' · '+fl.dest;
   $('codehelp').textContent=fl.clock+'　'+fl.plane+'　模拟航班。绿色路线从闸机延伸到 6A。按 F3 输入 '+fl.flight+'，回车直达登机口，按 E 检票或 T 自动登机。';
 }
 locate(false);
}""")
    put(" draw();\n}\nfunction draw(){", """ const a=schedule[p[0]];
 if(!showAll&&a){
   const pts=[...a.line,...a.body,[p[3],p[4]]],xs=pts.map(s=>s[0]),ys=pts.map(s=>s[1]);
   const left=Math.min(...xs),bottom=Math.min(...ys),right=Math.max(...xs),top=Math.max(...ys);
   camera.x=(left+right)/2;camera.y=(top+bottom)/2;
   camera.zoom=Math.min(wz/(right-left+22),hz/(top-bottom+22));
 }
 draw();
}
function draw(){""")
    put(' if(cx>=0&&cx<=w&&cy>=0&&cy<=h){',""" const a=schedule[v[0]];
 if(a){
   ctx.save();ctx.lineCap='round';ctx.lineJoin='round';
   const stroke=(line,col,s)=>{ctx.beginPath();line.forEach(([x,y],i)=>ctx[i?'lineTo':'moveTo'](...project(x,y)));ctx.strokeStyle=col;ctx.lineWidth=s;ctx.stroke()};
   stroke(a.body,'#acbdca',Math.max(3,2*a.r*camera.zoom));
   stroke(a.body,'#edf6ff',Math.max(1,2*a.r*camera.zoom-2.4));
   stroke(a.line,'#ffffff',6);stroke(a.line,'#087c75',3.4);
   let [x,y]=project(...a.line.at(-1));ctx.fillStyle='#0b414a';ctx.beginPath();ctx.arc(x,y,5,0,Math.PI*2);ctx.fill();
   ctx.fillText('6A',x+16,y-8);ctx.restore();
 }
 if(cx>=0&&cx<=w&&cy>=0&&cy<=h){""")
    from seat_guide import insert
    return insert(obj,db,template)
