"""Self-contained passenger seat and aisle preview for the offline WalkBoard guide."""
from collections import Counter
import json
from pathlib import Path

def seating(obj,db):
    # Use the same lateral positions, reserved seats and crossovers as the controller.
    proof=json.loads((Path(__file__).resolve().parents[1]/'Survey/Inside/BoardingProof.json').read_bytes())
    plans={}
    for key,typ in db['types'].items():
        plans[key]=dict(rows=[[r['letters'],r['x'],r['s']] for r in typ['rows']],
                        aisles=typ['aisles'],front=typ['cross'][0][0])
    states={}
    for stand,cabin in db['cabins'].items():
        key=cabin['type']
        spec=plans[key]
        mask=[]
        occupied=set(cabin['occupied']);busy=occupied|{'5D','8C'}
        for n,(letters,xs,_) in enumerate(spec['rows'],1):
            flags=[]
            for letter,x in zip(letters,xs):
                code=f'{n}{letter}'
                if code in occupied:flags.append('x');continue
                if code in busy:flags.append('r');continue
                choices=[]
                for index,a in enumerate(spec['aisles']):
                    if any(min(a,x)<other<max(a,x) and f'{n}{k}' in busy for k,other in zip(letters,xs)):continue
                    choices.append((abs(x-a),index))
                flags.append(str(min(choices)[1]) if choices else '-')
            mask.append(''.join(flags))
        tally=Counter(''.join(mask))
        stats=dict(available=tally['0']+tally['1'],obstructed=tally['-'],seated=tally['x'],reserved=tally['r'])
        assert stats==proof['access']['cabins'][stand] and mask[5][0]=='0'
        states[stand]=dict(type=key,rows=mask,free=stats['available'])
    for route in db['paths']:
        obj['schedule']['P'+str(route['shot'])]['stand']=route['stand']
    obj['seating']=dict(types=plans,cabins=states)

PANEL="""<dialog id="seatDialog" aria-labelledby="seatTitle">
<div class="ticketTop">
<div><div id="ticketId"></div><h2 id="seatTitle">客舱座位预览</h2><div id="ticketAircraft"></div></div>
<button type="button" id="dismissSeat" aria-label="关闭预览">×</button></div>
<div class="keyrow"><span>可选</span><span>预览</span><span>已有旅客</span><span>通行受阻</span></div>
<div id="cabinRows" tabindex="0" aria-label="从机头到机尾的座位布局"></div>
<div class="ticketBottom">
<div class="choiceLine"><strong id="chosenSeat" aria-live="polite"></strong><button class="action" id="showSeat">查看路线　→</button></div>
<p>这里只预览路线。进入游戏后按 <kbd>C</kbd> 选座。两位同行旅客使用 5D 和 8C。</p>
</div></dialog>
"""
STYLE="""
#chooseSeat{font-size:14px;display:inline-flex;align-items:center;gap:9px;white-space:nowrap;position:absolute;left:12px;top:12px;padding:6px 12px;border-radius:5px;color:white;background:var(--sea);box-shadow:0 1px 5px #0b363b19;font-weight:700;min-height:34px}
#chooseSeat[hidden]{display:none}
#seatDialog{padding:0;border:0;border-radius:15px;color:var(--ink);background:white;width:min(555px,95vw);max-width:95vw;max-height:94vh;max-height:94dvh;height:775px;overflow:hidden;box-shadow:0 24px 60px #04203038}
#seatDialog[open]{display:flex;flex-direction:column}
#seatDialog::backdrop{background:#051c2dc4}
.ticketTop,.choiceLine{display:flex;align-items:center;justify-content:space-between;gap:12px}
.ticketTop{padding:16px 24px;color:white;background:var(--deep)}
#ticketId{color:#a4f2db;font-size:14px;font-weight:600;letter-spacing:.04em}
#seatTitle{font-size:22px;margin:2px 0}#ticketAircraft{font-size:14px;color:#d3e4eb}
#dismissSeat{color:white;border:1px solid #a4d6dc90;border-radius:50%;font:22px/1 Arial;width:36px;height:36px;flex:none}
.keyrow{display:flex;align-items:center;justify-content:center;gap:22px;padding:12px 6px;font-size:13px;border-bottom:1px solid var(--line)}
.keyrow span{display:inline-flex;align-items:center;gap:6px}
.keyrow span:before{display:inline-block;content:"";width:14px;height:15px;border-radius:5px 5px 2px 2px;background:#c7eee5;border-bottom:2px solid #237d70}
.keyrow span:nth-child(2):before{background:#ffd777;border-color:#bd8622}
.keyrow span:nth-child(3):before{background:#62788a;border-color:#445867}
.keyrow span:nth-child(4):before{background:repeating-linear-gradient(-45deg,#fff 0px 3px,#becbd1 3px 5px);border-color:#bbc8d1}
#cabinRows{min-height:82px;overflow:auto;overscroll-behavior:contain;scrollbar-width:thin;padding:8px 10px;background:#f1f6f7;outline-offset:-3px}
#cabinRows .caption{text-align:center;color:#55727d;font:600 12px/2.4 "Microsoft YaHei",sans-serif;letter-spacing:.16em}
#cabinRows .srow{width:100%;max-width:460px;margin:0 auto;display:flex;align-items:stretch;justify-content:center;gap:5px;padding:3px 3px;color:#506775}
#cabinRows .srow[data-gap]{margin-top:18px}
#cabinRows .num{font:600 12px/32px Consolas,monospace;width:24px;text-align:center;flex:none}
#cabinRows .aisle{width:24px;min-width:10px;flex-shrink:1}
#cabinRows button{min-width:0;flex:0 1 36px;background:#c7eee5;color:#0a4a46;border-radius:7px 7px 3px 3px;line-height:27px;min-height:33px;border-bottom:3px solid #459385;font:600 14px Consolas,monospace;outline-offset:1px}
#cabinRows button:disabled{background:#62788a;border-color:#445867;color:white;cursor:default}
#cabinRows button[data-state="-"]{background:repeating-linear-gradient(-45deg,#fff 0px 3px,#d4dfe4 3px 5px);color:#687b87;border-color:#bbc8d1}
#cabinRows button[aria-pressed=true]{color:#503400;background:#ffd777;border-color:#b07c20}
.ticketBottom{padding:13px 24px 17px;border-top:1px solid var(--line)}
#chosenSeat{font-size:18px;color:var(--sea)}.ticketBottom p{font-size:13px;margin:7px 0 0;color:var(--mute)}
@media(max-width:580px){
.ticketTop,.ticketBottom{padding:11px 13px}#ticketId,#ticketAircraft{font-size:12px}
#seatTitle{font-size:19px}.keyrow{font-size:11px;gap:9px}.keyrow span{gap:3px}
#cabinRows{padding:8px 4px}#cabinRows .srow{gap:3px}#cabinRows .aisle{width:14px}
#cabinRows .num{width:17px;font-size:11px}#cabinRows button{flex-basis:32px}
#chooseSeat{font-size:12px;padding:5px 8px;top:9px;left:7px}
#chosenSeat{font-size:15px}.choiceLine{gap:4px}.ticketBottom p{font-size:12px}
.details .tools{gap:3px;top:9px;right:7px}.details .tools button{font-size:12px;min-width:27px;padding:2px 6px}}
@media(max-height:475px){.ticketTop,.ticketBottom{padding:6px 15px}.keyrow{padding:5px}.ticketBottom p{margin-top:1px;font-size:12px}#ticketId{display:none}}
"""
SCRIPT="""
const seatDialog=$('seatDialog'), seatList=$('cabinRows');
let previewChair=null;
const seatPlan=fl=>seating.types[seating.cabins[fl.stand].type];
const seatCode=fl=>fl.preview?fl.preview.code:'6A';
function seatInfo(fl){
 $('chooseSeat').hidden=false;
 $('chooseSeat').textContent='座位图 · '+seatCode(fl);
 $('codehelp').textContent=fl.clock+'　'+fl.plane+'　模拟航班。绿色路线从闸机延伸到 '+seatCode(fl)+'。按 F3 输入 '+fl.flight+'，回车直达登机口，按 E 检票或 T 自动登机。';
}
function seatPosition(fl,r,c){
 const plan=seatPlan(fl),[letters,coords,station]=plan.rows[r],state=seating.cabins[fl.stand].rows[r][c];
 if(state!=='0'&&state!=='1')return null;
 const aisle=plan.aisles[Number(state)],x=coords[c];
 const side=plan.aisles.length===1?'':Number(state)?'右侧':'左侧';
 const index=coords.findIndex(u=>u>aisle);
 const kind=c===0||c===coords.length-1?'靠窗':(index===c||index-1===c?'靠过道':'中间座');
 const [origin,end]=fl.body,dx=end[0]-origin[0],dy=end[1]-origin[1],length=Math.hypot(dx,dy);
 const at=(l,s)=>[origin[0]+(dx*s-dy*l)/length,origin[1]+(dy*s+dx*l)/length];
 const last=[at(aisle,plan.front),at(aisle,station),at(x,station)];
 return {r,c,code:String(r+1)+letters[c],kind,side,tail:last};
}
function drawCabin(fl){
 const spec=seatPlan(fl),layout=seating.cabins[fl.stand],fragment=document.createDocumentFragment();
 const selected=fl.preview||seatPosition(fl,5,0);
 let currentButton=null;
 function pick(b,item){
    if(currentButton)currentButton.setAttribute('aria-pressed','false');
    b.setAttribute('aria-pressed','true');currentButton=b;previewChair=item;
    $('chosenSeat').textContent=item.code+' · '+item.kind+(item.side?' · '+item.side+'过道':'');
 }
 fragment.append(node('div','机头　/　前舱门','caption'));
 spec.rows.forEach(([letters,xs,station],r)=>{
    const row=node('div','','srow');
    if(r>0&&station-spec.rows[r-1][2]>1.5)row.dataset.gap='';
    row.append(node('span',String(r+1),'num'));
    for(let c=0;c<letters.length;c++){
       if(c>0&&spec.aisles.some(x=>xs[c-1]<x&&x<xs[c]))row.append(node('span','','aisle'));
       const state=layout.rows[r][c],data=seatPosition(fl,r,c);
       const seat=node('button',letters[c]);
       seat.type='button';seat.dataset.state=state;seat.dataset.code=String(r+1)+letters[c];
       const reason=data?data.kind:state==='r'?'同行旅客':state==='x'?'已有旅客':'通行受阻';
       seat.setAttribute('aria-label',seat.dataset.code+' '+reason);seat.title=seat.getAttribute('aria-label');
       if(data){
          seat.onclick=()=>pick(seat,data);
          seat.setAttribute('aria-pressed','false');
          if(selected.code===data.code)pick(seat,data);
       }else seat.disabled=true;
       row.append(seat);
    }
    row.append(node('span',String(r+1),'num'));fragment.append(row);
 });
 fragment.append(node('div','后舱　/　机尾','caption'));
 seatList.replaceChildren(fragment);
 return currentButton;
}
$('chooseSeat').onclick=()=>{
 if(current<0)return;
 const v=places[current],fl=schedule[v[0]];if(!fl)return;
 const layout=seating.cabins[fl.stand];
 $('ticketId').textContent=v[5]+'　'+v[7]+' 登机口　/　'+fl.flight;
 $('seatTitle').textContent='上海浦东 → '+fl.dest;
 $('ticketAircraft').textContent=fl.plane+'　'+layout.rows.length+' 排 · '+layout.free+' 个可选座位';
 const chosen=drawCabin(fl);
 seatDialog.showModal();
 chosen.focus({preventScroll:true});
 const y=chosen.offsetTop-seatList.offsetTop;
 seatList.scrollTop=(y+chosen.offsetHeight+20<=seatList.clientHeight)?0:Math.max(0,y-seatList.clientHeight*.42);
};
$('dismissSeat').onclick=()=>seatDialog.close();
seatDialog.addEventListener('click',e=>{
 if(e.target!==seatDialog)return;
 const box=seatDialog.getBoundingClientRect();
 if(e.clientX<box.left||e.clientX>box.right||e.clientY<box.top||e.clientY>box.bottom)seatDialog.close();
});
$('showSeat').onclick=()=>{
 const f=schedule[places[current][0]];if(!f||!previewChair)return;
 if(!f.entry)f.entry=f.line.slice(0,-2);
 const right=previewChair.tail[0];
 const home=f.entry.at(-1);
 const tail=Math.hypot(home[0]-right[0],home[1]-right[1])<.025?previewChair.tail.slice(1):previewChair.tail;
 f.preview=previewChair;f.line=[...f.entry,...tail];
 seatDialog.close();seatInfo(f);locate(false);
};
"""

def insert(obj,db,text):
    seating(obj,db)
    def put(a,b):
        nonlocal text
        assert text.count(a)==1,a
        text=text.replace(a,b)
    put('schedule,nightViews}', 'schedule,nightViews,seating}')
    put('</style>',STYLE+'</style>')
    put('<section id="keys">',PANEL+'<section id="keys">')
    put('<div class="tools">','<button type="button" id="chooseSeat" aria-haspopup="dialog" hidden>座位图</button><div class="tools">')
    put(" ctx.fillStyle='#415e6d';ctx.font=", " ctx.save();if(schedule[v[0]])ctx.translate(0,47);ctx.fillStyle='#415e6d';ctx.font=")
    put('ctx.lineTo(15,33);ctx.fill();','ctx.lineTo(15,33);ctx.fill();ctx.restore();')
    put('function select(i,btn){',SCRIPT+"\nfunction select(i,btn){\n $('chooseSeat').hidden=true;")
    start=text.index("   $('codehelp').textContent=fl.clock")
    end=text.index('\n',start)
    text=text[:start]+'   seatInfo(fl);'+text[end:]
    put("ctx.fillText('6A',x+16,y-8)", "ctx.fillText(seatCode(a),Math.max(4,Math.min(x+16,w-30)),Math.max(16,y-8))")
    return text
