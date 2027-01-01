"""Render the local Win64 scene and edit the 30fps demonstration with optional Chinese captions."""
import sys, subprocess, wave, hashlib, json, os, math, argparse, shutil
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'Data'/'Passenger'
OUT=ROOT/'Walk'
PROOF=ROOT/'Survey'/'Inside'
DIR=ROOT/'Renders'
groups=[
 ('ReelHalls',0,True,120,[
  ('Start','T1    7 号门出发厅'),('view1','T1    国内值机区'),('view10','T1    14 号登机口'),
  ('view41','S1    国际出发中庭'),('view28','交通中心    五洲中路'),('Aviation','五洲北路    航空展示'),
  ('EastStart','T2    24 号门出发厅'),('view6','T2    前往二层'),('view21','T2    行李提取'),
  ('Whale','C75    长须鲸展'),('C77play','C77    婴幼儿休憩区'),('SitT2','C77    临窗候机'),
  ('Porcelain','D90    机场博物馆')]),
 ('ReelPlatform',0,False,120,[('TrainT2Intl','T2    旅客捷运站')]),
 ('ReelOnboard',0,True,156,[('TrainT2Intl','捷运东线    乘车前往 S2')]),
 ('ReelGold',1,False,120,[('S2heart','S2    中庭'),('view57','S2    国际出发长廊')]),
 ('ReelNight',2,True,120,[('S2_G171','S2    G171 登机口'),('SitS2','S2    夜间候机')])]
FPS=30
FS=24000
def duration():return sum(g[3]*len(g[4]) for g in groups)
def cli(cmd,log=None):
    print('Starting',cmd[0],log.name if log else '',flush=True)
    if log:
        with log.open('w',encoding='utf8') as f:subprocess.run(cmd,cwd=ROOT,stdout=f,stderr=subprocess.STDOUT,check=True)
    else:subprocess.run(cmd,cwd=ROOT,check=True)
def render(exe,replace):
    refs=json.loads((ROOT/'PVGAtlas'/'Content'/'PassengerData'/'PVG_Walk.json').read_bytes())
    ids={s['id']:str(s['shot']) for s in refs['spots']}
    assert exe.is_file()
    for group,hour,ride,frames,shots in groups:
        path=DIR/group
        n=frames*len(shots)
        opts=['pwsh','-NoProfile','-ExecutionPolicy','Bypass','-File','BuildTools/render.ps1','-Exe',str(exe),
            '-Set',group,'-Views','+'.join(ids[key] for key,_ in shots),'-Time',str(hour),'-Width','1920',
            '-Height','1080','-Settle','51','-Film',str(n),'-Step','1']
        if ride:opts+=['-Ride']
        ready=all((path/f'Frame_{i:05}.png').is_file() for i in range(n))
        if not ready or replace:
            print(group,n,'frames',flush=True)
            cli(opts,PROOF/(group+'.log'))
        assert 'PVG_SEQUENCE_DONE' in (path/'engine.log').read_text('utf8',errors='replace')
        assert all((path/f'Frame_{i:05}.png').stat().st_size>250000 for i in range(n)),group
        print(group,'done',flush=True)

def clip(name):
    with wave.open(str(DATA/('S_'+name+'.wav')),'rb') as w:
        assert w.getsampwidth()==2 and w.getframerate()==FS and w.getnchannels() in (1,2)
        a=np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').reshape(-1,w.getnchannels()).astype('float32')/32768.
    if a.shape[1]==1:a=np.repeat(a,2,axis=1)
    return a
def sound():
    # Mix the same 24 kHz local assets used by the UE player, independently of
    # offline render time. All announcements use the existing Windows SAPI reads.
    count=round(FS*duration()/FPS)
    bus=np.zeros((count,2),dtype='float32');clock=np.arange(count,dtype='float32')/FS
    def add(name,start,gain=1.,speed=1.,side=0.,length=None):
        b=clip(name)
        if speed!=1.:
            i=np.arange(0,len(b)-1,speed);ref=np.arange(len(b))
            b=np.stack([np.interp(i,ref,x) for x in b.T],axis=1)
        if length is not None:
            n=round(length*FS);b=np.tile(b,(1+n//len(b),1))[:n]
        k=round(start*FS);n=min(count-k,len(b));b=b[:n].copy()
        fade=min(len(b)//4,round(FS*(.137 if n>FS else .012)))
        if fade:b[:fade]*=np.linspace(0.,1.,fade)[:,None];b[-fade:]*=np.linspace(1.,0.,fade)[:,None]
        b*=np.array([1.-side,1.+side])[None,:]
        bus[k:k+n]+=b*(gain if np.isscalar(gain) else gain[k:k+n,None])
    def curve(keys):
        return np.interp(clock,[p for p,v in keys],[v for p,v in keys]).astype('float32')
    crowd=curve([(0.,.182),(1.,.165),(7.,.152),(8.,.097),(16.,.16),(24.,.194),(28.,.168),
        (32.,.137),(35.91,.142),(41.,.092),(45.,.079),(48.,.042),(51.84,.041),
        (52.26,.077),(55.5,.089),(56.,.018),(61.,.021),(61.45,.163),(65.2,.108),
        (69.3,.088),(73.2,.067),(77.2,.037)])
    add('crowd',0.,crowd,length=duration()/FPS)
    add('ventilation',0.,.046,length=duration()/FPS)
    add('pa_welcome',.81,.342)
    add('rollers',15.81,.099,length=4.35)
    add('rollers',28.14,.132,length=7.89)
    add('bell',27.667,.178)
    add('bell',52.116,.264)
    add('train',51.59,.208,length=9.61)
    add('pa_rail',52.451,.356)
    add('bell',60.373,.213)
    # Step groups follow the slow camera pushes. The seat, rail and lift take
    # static or moving-floor views without added footsteps.
    rnd=np.random.default_rng(68421)
    for start,kind in [(0,'stone'),(4,'stone'),(8,'rubber'),(12,'stone'),(16,'rubber'),
            (20,'stone'),(24,'stone'),(32,'stone'),(36,'stone'),(40,'rubber'),(48,'rubber'),
            (52,'stone'),(61.2,'stone'),(65.2,'rubber'),(69.2,'rubber')]:
        for j,t in enumerate([.53,1.405,2.146,3.075]):
            take=(j+int(start*.27))%3
            add('step_'+kind+('' if take==0 else str(take+1)),start+t+rnd.uniform(-.04,.04),
                rnd.uniform(.099,.161),rnd.uniform(.963,1.047),.151*(-1)**j)
    bus*=curve([(0.,0.),(.522,1.),(76.14,1.),(77.184,0.)])[:,None]
    bus=.923*np.tanh(bus*2.18)
    assert np.isfinite(bus).all() and np.max(np.abs(bus))<.98
    with wave.open(str(PROOF/'Tour.wav'),'wb') as w:
        w.setnchannels(2);w.setframerate(FS);w.setsampwidth(2)
        w.writeframes(np.round(bus*32767.).astype('<i2').tobytes())
    print('Mix',round(len(bus)/FS,3),'sec rms',float(np.sqrt(np.mean(bus**2))),'peak',float(np.max(abs(bus))))
def stamps():
    def ts(ms):return '%02d:%02d:%02d,%03d'%(ms//3600000,(ms//60000)%60,(ms//1000)%60,ms%1000)
    start=0;no=1;srt=[]
    meta=[';FFMETADATA1','title=浦东国际机场 · 旅客漫游','comment=PVG Atlas  /  UE 5.9  /  旅客场景演示']
    for group,hour,ride,frames,shots in groups:
        for key,name in shots:
            a=round(start*1000/FPS);b=round((start+frames)*1000/FPS)
            srt.append(f'{no}\n{ts(a+140)} --> {ts(b-290)}\n{name}\n\n')
            meta+=['[CHAPTER]','TIMEBASE=1/1000',f'START={a}',f'END={b}','title='+name]
            no+=1;start+=frames
    (PROOF/'Tour.srt').write_text(''.join(srt),'utf8')
    (PROOF/'Tour.txt').write_text('\n'.join(meta)+'\n','utf8')

def verify(ff,file):
    cmd=[ff,'-loglevel','error','-nostats','-xerror','-threads','6','-i',str(file),'-map','0:v:0','-map','0:a:0',
        '-progress','pipe:1','-f','null','-']
    out=subprocess.run(cmd,check=True,capture_output=True,encoding='utf-8')
    a={k:v.strip() for k,v in [s.split('=',1) for s in out.stdout.splitlines() if '=' in s]}
    assert int(a['frame'])==duration() and a['progress']=='end',a
    sub=subprocess.run([ff,'-loglevel','error','-i',str(file),'-map','0:s:0','-c:s','srt','-f','srt','-'],
        check=True,capture_output=True,encoding='utf8').stdout
    assert all(name in sub for *_,shots in groups for key,name in shots)
    with file.open('rb') as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
    result=dict(frames=duration(),fps=FPS,duration=duration()/FPS,shots=sum(len(g[4]) for g in groups),
        size=file.stat().st_size,sha256=digest,decode='ok',captions='ok')
    (PROOF/'Film.json').write_text(json.dumps(result,indent=2),'utf8')
    print(result)
def encode(ff):
    sound();stamps()
    cmd=[ff,'-hide_banner','-y','-nostdin','-nostats','-filter_complex_threads','3']
    edits=[];offset=0
    for group,hour,ride,n,shots in groups:
        path=DIR/group
        assert len(list(path.glob('Frame_*.png')))==n*len(shots),group
        for i in range(len(shots)):
            edits.append(str(round(offset/FPS,5)))
            offset+=n
        cmd+=['-threads','2','-framerate',str(FPS),'-start_number','0','-i',str(path/'Frame_%05d.png')]
    a=len(groups)
    cmd+=['-i',str(PROOF/'Tour.wav'),'-i',str(PROOF/'Tour.srt'),'-f','ffmetadata','-i',str(PROOF/'Tour.txt')]
    # Preserve the UE frames. Hard cuts between vantage points with a short fade at the end.
    graph=''.join(f'[{i}:v]' for i in range(a))+f'concat=n={a}:v=1:a=0,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,fade=t=out:st={duration()/FPS-.63}:d=0.61[v]'
    movie=OUT/'漫游实录.mp4';temp=PROOF/'Tour_work.mp4'
    cmd+=['-filter_complex',graph,'-map','[v]','-map',f'{a}:a:0','-map',f'{a+1}:s:0',
       '-map_metadata',str(a+2),'-map_chapters',str(a+2),'-c:v','libx264','-preset','medium','-crf','17',
       '-threads:v','6','-profile:v','high','-level:v','4.1','-g','60','-force_key_frames',','.join(edits),
       '-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709',
       '-c:a','aac','-ac','2','-ar','48000','-b:a','192k','-c:s','mov_text','-disposition:s:0','0',
       '-metadata:s:s:0','language=zho','-metadata:s:s:0','title=旅客空间','-movflags','+faststart',str(temp)]
    cli(cmd,PROOF/'Tour_encode.log')
    verify(ff,temp)
    os.replace(temp,movie)
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('mode',choices=['capture','encode','all','verify','sound'])
    parser.add_argument('--ffmpeg',default='ffmpeg')
    parser.add_argument('--exe',type=Path,default=OUT/'Windows/PVGAtlas/Binaries/Win64/PVGAtlas.exe')
    parser.add_argument('--fresh',action='store_true')
    args=parser.parse_args()
    OUT.mkdir(exist_ok=True);PROOF.mkdir(exist_ok=True,parents=True)
    if args.mode in ('capture','all'):render(args.exe.resolve(),args.fresh)
    if args.mode in ('encode','all'):encode(args.ffmpeg)
    if args.mode=='verify':verify(args.ffmpeg,OUT/'漫游实录.mp4')
    if args.mode=='sound':sound();stamps()
if __name__=='__main__':main()
