"""Rasterize original bilingual typography and vector signage into mipmapped UV atlases."""
from inside.core import *
from inside import schedule
from PIL import Image,ImageDraw,ImageFont
from functools import lru_cache
from random import Random

EDGE=4096
GAP=7
atlas=[]
pockets=[]
INK='#061d57';AZURE='#074abe';WHITE0='#f6fbff';YEL='#ffd129';COLD='#75dffe';BLACK='#10181f'
TIME='08:35'
@lru_cache(None)
def face(size,mode='cn'):
    ff={'cn':'msyhbd.ttc','body':'msyh.ttc','en':'arialbd.ttf','num':'arial.ttf','thin':'Deng.ttf','alt':'Dengb.ttf','rail':'ARIALN.TTF','cond':'ARIALNB.TTF','s':'segoeuisymbol.ttf'}
    return ImageFont.truetype(str(Path(os.environ['WINDIR'])/'Fonts'/ff[mode]),int(size),index=0)
def put(d,x,y,label,h,w,color=WHITE0,mode='cn',align='mm'):
    if not label or h<1 or w<1:return
    # Several secondary lines combine Chinese and English. Arial cannot display CJK.
    if mode in ('en','num','cond','rail') and any('\u3400'<=ch<='\u9fff' for ch in label):
        mode='cn' if mode in ('en','cond') else 'body'
    # Choose a real font size to fit the available width. No bitmap stretching of letters.
    size=max(5,round(h*(1.32 if mode in ('en','num','cond','rail') else 1.05)))
    while size>5:
        f=face(size,mode)
        box=f.getbbox(label)
        k=min(w/max(1,box[2]-box[0]),h/max(1,box[3]-box[1]))
        if k>=.995:break
        size=min(size-1,max(5,int(k*size)))
    f=face(size,mode)
    b=f.getbbox(label)
    u,v=x-b[0],y-b[1]
    if align[0]=='m':u-=(b[2]-b[0])/2
    if align[0]=='r':u-=b[2]-b[0]
    v-=(b[3]-b[1])/2
    d.text((round(u),round(v)),label,font=f,fill=color)
def icon(d,x,y,size,code,color=WHITE0):
    s=size
    def pos(points):return [(x+u*s,y+v*s) for u,v in points]
    def seg(points,wd=.079):d.line(pos(points),color,width=max(1,round(wd*s)),joint='curve')
    def circle0(u,v,r):d.ellipse((x+(u-r)*s,y+(v-r)*s,x+(u+r)*s,y+(v+r)*s),fill=color)
    if code in ('up','down','left','right','nl','nr','sl','sr'):
        a=radians(dict(up=0,down=180,left=-90,right=90,nl=-45,nr=45,sl=-135,sr=135)[code])
        d.polygon(pos([(u*cos(a)-v*sin(a),u*sin(a)+v*cos(a)) for u,v in [(0,-.49),(.45,-.04),(.34,.075),(.078,-.19),(.078,.47),(-.078,.47),(-.078,-.19),(-.34,.075),(-.45,-.04)]]),color)
    elif code in ('air','land'):
        a=-.38 if code=='air' else .26
        d.polygon(pos([(u*cos(a)-v*sin(a),u*sin(a)+v*cos(a)) for u,v in [(-.49,-.22),(-.42,-.22),(-.26,-.073),(-.12,-.073),(-.29,-.4),(-.17,-.4),(.12,-.073),(.39,-.073),(.49,-.017),(.49,.021),(.42,.054),(.12,.06),(-.16,.365),(-.28,.365),(-.115,.06),(-.4,.06)]]),color)
        seg([(-.48,.46),(.48,.46)],.057)
    elif code=='bag':
        seg([(-.15,-.13),(-.15,-.36),(.15,-.36),(.15,-.13)],.06)
        for a,b in [(-.43,-.29),(-.225,.225),(.29,.43)]:d.rectangle(pos([(a,-.18),(b,.35)]),fill=color)
    elif code=='wc':
        for u in (-.245,.245):
            circle0(u,-.34,.088)
            seg([(u,-.18),(u,.12)],.134);seg([(u-.15,.088),(u-.12,-.15),(u+.12,-.15),(u+.15,.088)],.055)
            for j in (-1,1):seg([(u+j*.066,.07),(u+j*.066,.43)],.068)
        d.polygon(pos([(.24,-.14),(.065,.20),(.418,.20)]),color)
        seg([(0,-.45),(0,.46)],.02)
    elif code=='bus':
        d.rounded_rectangle(pos([(-.349,-.426),(.349,.324)]),radius=s*.071,outline=color,width=max(1,round(s*.059)))
        d.rectangle(pos([(-.261,-.221),(.261,.051)]),fill=color)
        seg([(-.166,-.326),(.166,-.326)],.047)
        for i in (-1,1):
            circle0(i*.207,.186,.052)
            seg([(i*.22,.33),(i*.22,.43)],.115)
            seg([(i*.32,-.221),(i*.436,-.221),(i*.436,-.079)],.047)
    elif code in ('train','metro'):
        d.rounded_rectangle(pos([(-.36,-.44),(.36,.26)]),radius=s*.11,outline=color,width=round(s*.066))
        d.rectangle(pos([(-.235,-.26),(.235,-.045)]),fill=color)
        for i in (-1,1):
            circle0(i*.202,.107,.058);seg([(i*.19,.25),(i*.37,.47)],.053)
        seg([(-.285,.37),(.285,.37)],.04)
    elif code=='lift':
        d.rectangle(pos([(-.45,-.16),(.45,.43)]),outline=color,width=round(s*.06))
        for i in (-1,1):
            icon(d,x+i*s*.195,y-.335*s,s*.297,'up' if i<0 else 'down',color)
            circle0(i*.14,.003,.059);seg([(i*.14,.1),(i*.14,.3)],.119)
    elif code=='info':
        d.ellipse(pos([(-.457,-.457),(.457,.457)]),outline=color,width=round(s*.059))
        put(d,x,y,'?',s*.58,s*.52,color,'en')
    elif code=='drink':
        d.polygon(pos([(0,-.46),(-.28,.07),(.28,.07)]),color);circle0(0,.126,.282)
    elif code=='power':
        d.polygon(pos([(-.03,-.45),(.22,-.45),(.02,-.05),(.32,-.05),(-.17,.49),(-.015,.12),(-.31,.12)]),color)
    elif code=='exit':
        seg([(.21,-.44),(-.36,-.44),(-.36,.44),(.21,.44)],.076)
        icon(d,x+.12*s,y,.69*s,'right',color)
    elif code=='medical':
        seg([(0,-.417),(0,.417)],.242);seg([(-.417,0),(.417,0)],.242)
    elif code=='coffee':
        d.rectangle(pos([(-.35,-.06),(.17,.287)]),fill=color)
        d.ellipse(pos([(.086,-.06),(.38,.215)]),outline=color,width=round(.063*s))
        seg([(-.45,.397),(.42,.397)],.06)
        for j in (-.24,-.076,.085):seg([(j,-.16),(j-.039,-.26),(j,-.389)],.044)
    elif code:put(d,x,y,code,s*.74,s*.93,color)
DEST=[('北京首都','PEK','A330'),('广州','CAN','C919'),('深圳','SZX','B738'),('成都天府','TFU','A321'),('重庆','CKG','A320'),('昆明','KMG','B789'),('西安','XIY','A320'),('厦门','XMN','B738'),('大连','DLC','A320'),('三亚','SYX','A321'),('长沙','CSX','A320'),('青岛','TAO','B738')]
INTL=[('东京成田','NRT','A333'),('巴黎','CDG','B77W'),('伦敦','LHR','A359'),('新加坡','SIN','A359'),('首尔仁川','ICN','B738'),('香港','HKG','A321'),('曼谷','BKK','A333'),('悉尼','SYD','B789'),('大阪','KIX','A321'),('法兰克福','FRA','B77W'),('台北桃园','TPE','A333'),('迪拜','DXB','A388')]
def timetable(d,x,y,w,h,what,eng,idx,arrival=False):
    d.rectangle((x,y,x+w,y+h),fill=BLACK)
    d.rectangle((x,y,x+w,y+h*.135),fill='#113678')
    icon(d,x+w*.049,y+h*.067,.067*w,'land' if arrival else 'air',YEL)
    put(d,x+.105*w,y+.067*h,what,.074*h,.29*w,YEL,'cn','lm')
    put(d,x+.43*w,y+.068*h,eng,.052*h,.34*w,WHITE0,'en','lm')
    put(d,x+.91*w,y+.068*h,TIME,h*.058,.135*w,WHITE0,'num')
    rows=schedule.listing(idx,arrival)
    size=min(len(rows),16 if h/w>.95 else 10 if h/w>.52 else 7)
    s=.794*h/(size+1)
    for i in range(size+1):
        base=y+h*.146+s*i
        if i%2==1:d.rectangle((x,base,x+w,base+s*.971),'#182736')
        if i==0:row=['时间','航班','始发地' if arrival else '目的地','航站楼','转盘' if arrival else '登机口','状态']
        else:
            row=list(rows[i-1])
            row[2]=(INTL if idx%2 else DEST)[row[2]][0]
        for k,(s0,c,mw) in enumerate(zip(row,[.072,.23,.417,.60,.735,.896],[.121,.146,.188,.118,.112,.163])):
            col='#a6c6dc' if not i else ('#6ce9a1' if i<3 else '#fdd472') if k==5 else '#f9bb54' if k in [0,4] else WHITE0
            put(d,x+c*w,base+s*.49,s0,s*.582,mw*w,col,'cn' if not i or k in [2,5] else 'cond')
    put(d,x+w*.49,y+h*.968,'浦东国际机场     SHANGHAI PUDONG     ·     PVG     /     模拟航班   DEMO',h*.028,w*.88,'#c2e1ea','body')
def theme(d,x,y,w,h,what,eng,idx):
    # Original poster panels, lit like a city campaign, no photographic content.
    tone,light,base=[('#06365c','#34abc8','#f0c790'),('#672337','#dc6c55','#fcc479'),('#155456','#81c2a8','#ededa1'),('#1d316c','#5373da','#fedfbe'),('#482561','#b76292','#ffe2ba')][idx%5]
    r=Random(idx*57+24)
    def c(a):return tuple(int(a[i:i+2],16) for i in (1,3,5))
    for j in range(h):
        f=j/h
        d.line((x,y+j,x+w,y+j),fill=tuple(int(a+(b-a)*f) for a,b in zip(c(tone),c(light))))
    spot=min(w,h)*.15
    dx,dy=x+.73*w,y+.47*h
    d.ellipse((dx-spot,dy-spot,dx+spot,dy+spot),fill=base)
    for v in range(29):
        x0=x+w*v/29;end=y+h*.86;floor0=end-r.uniform(.047,.235)*h
        d.rectangle((x0,floor0,x0+w*.04,end),fill=tone)
        for k in range(4):
            if r.random()>.5:d.rectangle((x0+2,floor0+5+k*4,x0+4,floor0+6+k*4),fill=base)
    sx=x+w*.65
    d.line((sx,y+h*.478,sx,y+h*.88),tone,max(1,int(w*.011)))
    for v,rad in [(.676,.036),(.776,.049),(.56,.019)]:
        k=min(w,h)*rad;d.ellipse((sx-k,y+h*v-k,sx+k,y+h*v+k),fill=tone)
    d.polygon([(x+w*.71,y+h*.861),(x+w*.75,y+h*.51),(x+w*.819,y+h*.49),(x+w*.789,y+h*.861)],tone)
    for k in range(7):
        j=y+h*(.874+k*.015)
        d.line((x+w*r.random()*.46,j,x+w*(.54+.45*r.random()),j),base,max(1,h//250))
    put(d,x+w*.081,y+h*.16,what,h*.13,w*.86,WHITE0,'cn','lm')
    put(d,x+w*.085,y+h*.298,eng,h*.063,w*.84,base,'rail','lm')
    put(d,x+w*.085,y+h*.425,'SHANGHAI   /   PVG',h*.04,w*.61,WHITE0,'en','lm')
def locate(w,h):
    pw,ph=w+2*GAP,h+2*GAP
    for i,shelves in enumerate(pockets):
        for slot in shelves:
            x,y,r=slot
            if x+pw<EDGE and ph<=r<=ph*1.25+4:
                slot[0]+=pw
                return i,x+GAP,y+GAP
        newy=shelves[-1][1]+shelves[-1][2]
        if newy+ph<EDGE:
            shelves.append([pw,newy,ph])
            return i,GAP,newy+GAP
    pockets.append([[pw,0,ph]])
    atlas.append(Image.new('RGB',(EDGE,EDGE),'#121821'))
    return len(atlas)-1,GAP,GAP

@lru_cache(None)
def create(w,h,text,eng,style,ico,arrow,idx,bg,fg,highlight):
    i,x,y=locate(w,h)
    d=ImageDraw.Draw(atlas[i])
    d.rectangle((x-GAP,y-GAP,x+w+GAP-1,y+h+GAP-1),fill=bg)
    if style=='poster':
        theme(d,x,y,w,h,text,eng,idx)
    elif style in ['flight','arrive']:
        timetable(d,x,y,w,h,text,eng,idx,style=='arrive')
    elif style=='reclaim':
        # Simulated status screen with a belt graphic and a bag delivery indicator.
        d.rectangle((x,y,x+w,y+h),fill='#0e1c30')
        d.rectangle((x,y,x+w,y+h*.18),fill='#125381')
        icon(d,x+w*.09,y+h*.091,w*.103,'bag',YEL)
        put(d,x+w*.571,y+h*.092,'行李提取   BAGGAGE CLAIM   /   模拟',h*.067,w*.798,WHITE0)
        eng,bank,k,tm,state=schedule.arrive(int(text))
        assert bank==idx
        cn,abbr,_=(INTL if bank%2 else DEST)[k]
        put(d,x+w*.06,y+h*.289,cn,h*.115,w*.584,WHITE0,'cn','lm')
        put(d,x+w*.925,y+h*.297,abbr,h*.098,w*.261,YEL,'en','rm')
        put(d,x+w*.06,y+h*.44,eng,h*.087,w*.454,YEL,'cond','lm')
        put(d,x+w*.924,y+h*.44,state,h*.069,w*.393,'#73ecb7','cn','rm')
        d.rectangle((x+w*.028,y+h*.526,x+w*.972,y+h*.948),fill='#25405a')
        d.rounded_rectangle((x+w*.096,y+h*.591,x+w*.904,y+h*.883),radius=h*.146,fill='#8f9eab')
        d.rounded_rectangle((x+w*.175,y+h*.654,x+w*.825,y+h*.819),radius=h*.082,fill='#25405a')
        for u,v,col in [(.681,.624,'#f8d287'),(.289,.624,'#7c512a'),(.462,.85,'#de7146'),(.734,.85,'#166985')]:
            d.rounded_rectangle((x+w*(u-.055),y+h*(v-.029),x+w*(u+.055),y+h*(v+.029)),radius=2,fill=col)
        put(d,x+w*.5,y+h*.735,text,h*.119,w*.35,WHITE0,'en')
    elif style=='boarding':
        x2=x+w;y2=y+h
        d.rectangle((x,y,x2,y2),fill='#071935')
        d.rectangle((x,y,x2,y+h*.22),fill='#135d97')
        put(d,x+w*.052,y+h*.12,'上海浦东   PVG   /   模拟',h*.108,w*.48,WHITE0,'cn','lm')
        put(d,x+w*.95,y+h*.12,eng,h*.14,w*.33,YEL,'en','rm')
        if '/' in eng:
            for li,code in enumerate(eng.split('/')):
                k=code.strip()
                yy=y+h*(.346+.237*li)
                fl,bank,city,tm,state=schedule.depart(k)
                cn,abbr,air=(INTL if bank%2 else DEST)[city]
                put(d,x+.044*w,yy,k,.118*h,.159*w,YEL,'cond','lm')
                put(d,x+.23*w,yy,cn,.128*h,.276*w,WHITE0,'cn','lm')
                put(d,x+.669*w,yy,fl,.117*h,.268*w,WHITE0,'cond')
                put(d,x+.95*w,yy,tm,.111*h,.146*w,COLD,'en','rm')
            d.rectangle((x,y+h*.733,x2,y2),fill='#00785d')
            put(d,x+w*.5,y+h*.866,'正在登机   BOARDING',h*.136,.91*w,fg)
        else:
            text,bank,city,tm,state=schedule.depart(eng)
            cn,abbr,air=(INTL if bank%2 else DEST)[city]
            from inside.airside import stands
            for _,b in stands(eng):air=b['aircraft'].split('_')[1]
            boarding=state=='正在登机'
            put(d,x+w*.045,y+h*.39,cn,h*.22,w*.54,WHITE0,'cn','lm')
            put(d,x+w*.051,y+h*.591,abbr,h*.132,w*.27,COLD,'en','lm')
            put(d,x+w*.955,y+h*.41,text,h*.18,w*.398,YEL,'cond','rm')
            put(d,x+w*.955,y+h*.606,tm+'    '+air,h*.126,w*.47,fg,'rail','rm')
            d.rectangle((x,y+h*.733,x2,y2),fill='#00785d' if boarding else '#0957ac')
            put(d,x+w*.5,y+h*.866,'正在登机   BOARDING' if boarding else '请稍候   PLEASE WAIT',h*.136,.91*w,fg)
    elif style in ['counter','kiosk']:
        d.rectangle((x,y,x+w,y+h),'#e8f2ff')
        d.rectangle((x,y,x+w,y+h*.212),fill=bg)
        put(d,x+w*.049,y+h*.111,'上海浦东国际机场    PVG',h*.114,w*.81,fg,'cn','lm')
        icon(d,x+w*.909,y+h*.109,min(.125*h,.098*w),'air',YEL)
        put(d,x+w*.5,y+h*.382,text,h*.173,w*.932,INK,'cn')
        put(d,x+w*.5,y+h*.578,eng,h*.114,w*.912,'#135c9f','en')
        d.rectangle((x+w*.08,y+h*.712,x+w*.92,y+h*.932),fill='#267ab6' if idx%2 else '#004f88')
        put(d,x+w*.5,y+h*.827,'自助办理   START' if style=='kiosk' else '请准备有效证件     TRAVEL DOCUMENT',h*.079,w*.763,fg,'cn')
    elif style=='zone':
        put(d,x+w*.5,y+h*(.476 if not eng else .425),text,.613*h,w*.86,highlight,'en')
        if eng:put(d,x+w*.50,y+h*.84,eng,.132*h,w*.89,fg,'cn')
    elif style=='single':
        put(d,x+w*.5,y+h*.5,text,h*.793,w*.88,fg,'en' if text.isascii() else 'cn')
    elif style=='header':
        put(d,x+w*.50,y+h*.37,text,h*.47,w*.935,highlight,'cn' if not text.isascii() else 'en')
        put(d,x+w*.50,y+h*.79,eng,h*.206,w*.934,fg,'en')
    elif style=='banner':
        put(d,x+w*.5,y+h*.68,text,.36*h,w*.854,highlight,'en')
        put(d,x+w*.5,y+h*.906,eng,h*.061,w*.8,fg,'en')
    elif style=='map':
        d.rectangle((x,y,x+w,y+h),fill='#eef4f5')
        d.rectangle((x,y,x+w,y+h*.143),fill=bg)
        put(d,x+.066*w,y+.054*h,text,h*.052,w*.864,fg,'cn','lm')
        put(d,x+.066*w,y+.111*h,eng,h*.031,w*.869,YEL,'rail','lm')
        # One bank per main terminal and wing. MF is present only where public
        # arrival galleries use the mezzanine in this model.
        for j,(name,note,rows) in enumerate([
            ('T1','一号航站楼',[('3F','值机   1–32'),('2F','中转   交通中心'),('1F','到达   行李提取'),('B1','捷运    S1')]),
            ('T2','二号航站楼',[('3F','值机   D 口'),('MF','国际到达'),('2F','C 口   行李提取'),('1F','机场巴士'),('B1','捷运    S2')]),
            ('S1  /  S2','卫星厅',[('3F','国际出发     G'),('MF','国际到达'),('2F','国内混流     H'),('1F','中转   远机位'),('B1','捷运   Shuttle')])]):
            yy=y+(.174+.25*j)*h
            col=['#144579','#12676d','#674c27'][j]
            d.rounded_rectangle((x+.049*w,yy-.009*h,x+.942*w,yy+.035*h),radius=max(2,int(.008*h)),fill=col)
            put(d,x+.103*w,yy+.013*h,name,h*.031,w*.403,WHITE0,'en','lm')
            put(d,x+.901*w,yy+.013*h,note,h*.026,w*.491,WHITE0,'cn','rm')
            for k,(level,label) in enumerate(rows):
                zz=yy+(.058+.0388*k)*h
                put(d,x+.221*w,zz,level,h*.027,w*.197,col,'en','rm')
                put(d,x+.302*w,zz,label,h*.025,w*.599,INK,'cn','lm')
        d.rectangle((x,y+h*.935,x+w,y+h),fill='#1c3752')
        put(d,x+w*.5,y+h*.967,'T1   ⇄   S1             T2   ⇄   S2',h*.029,w*.914,YEL,'cn')
    elif style=='menu':
        put(d,x+w*.07,y+h*.143,text,h*.14,w*.86,highlight,'cn','lm')
        put(d,x+w*.08,y+h*.292,eng,h*.076,w*.83,fg,'en','lm')
        for j,t in enumerate(['美式咖啡     Americano','拿铁咖啡     Café Latte','气泡冷萃     Cold Brew','茉莉清茶     Green Tea','鲜榨果汁     Fresh Juice']):
            yy=y+h*(.457+j*.111)
            put(d,x+w*.08,yy,t,h*.057,w*.714,fg,'body','lm')
            put(d,x+w*.933,yy,str(22+(j*3)%7),h*.06,w*.125,highlight,'cond','rm')
    else:
        lo=x+.104*h;hi=x+w-.104*h
        if arrow and arrow in ('left','nl','sl'):
            icon(d,lo+h*.354,y+.5*h,.61*h,arrow,highlight);lo+=h*.84
        if ico:
            icon(d,lo+h*.43,y+.5*h,.73*h,ico,highlight);lo+=h*.955
        if arrow and arrow not in ('left','nl','sl'):
            icon(d,hi-h*.354,y+.5*h,.61*h,arrow,highlight);hi-=h*.84
        if eng:
            put(d,(lo+hi)*.5,y+.331*h,text,h*.417,hi-lo,fg,'cn' if not text.isascii() else 'en')
            put(d,(lo+hi)*.5,y+.789*h,eng,h*.224,hi-lo,fg if style!='pair' else highlight,'en')
        elif text:put(d,(lo+hi)*.5,y+h*.5,text,h*.628,hi-lo,fg,'en' if text.isascii() else 'cn')
    return i,(x+.5)/EDGE,(y+.5)/EDGE,(x+w-.5)/EDGE,(y+h-.5)/EDGE
def paint(owner,frame,width,height,text,eng='',*,style='nav',ico='',arrow='',idx=0,bg=INK,fg=WHITE0,hi=YEL,power=1.36,px=0,reverse=False,tilt=0):
    ratio=width/height
    h=px or dict(flight=430,arrive=430,boarding=184,kiosk=146,counter=130,menu=285,poster=408,banner=232,zone=180,map=410,single=80).get(style,106)
    if width>6:h=max(h,151)
    w=min(round(h*ratio),1240 if not style in ['flight','arrive'] else 1480)
    w=max(32,w)
    h=max(25,round(w/ratio))
    page,u,v,r,b=create(w,h,str(text),eng,style,ico,arrow,int(idx),bg,fg,hi)
    base=owner.use('Way%02d'%page)
    rot=frame.shift(a=180) if reverse else frame
    half=width*.5
    depth=.5*height*sin(radians(tilt))
    top=.5*height*cos(radians(tilt))
    pts=[rot.pt(-half,-depth,-top),rot.pt(half,-depth,-top),rot.pt(half,depth,top),rot.pt(-half,depth,top)]
    norm=np.cross(np.subtract(pts[1],pts[0]),np.subtract(pts[3],pts[0]))
    norm/=np.linalg.norm(norm)
    base.explicit(pts,[norm]*4,[(u,b),(r,b),(r,v),(u,v)],(1.,1.,1.,.34,0.,power),[(0,1,2),(0,2,3)])
    if isinstance(owner,Deck):LABELS.append([owner.id,style,text,eng,*pair(rot.p),round(rot.z,3),round(rot.a,2),round(width,3),round(height,3)])
def publish():
    for i,img in enumerate(atlas):
        img.save(OUT/('PVG_Way%02d.png'%i),compress_level=3)
    file_json(BUILD/'signage.json',LABELS)
    print('Wayfinding',len(atlas),'atlases',create.cache_info(),'panels',len(LABELS),flush=True)

