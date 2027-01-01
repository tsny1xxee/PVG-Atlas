"""Add reversible chapter metadata from the WalkBoard replay without re-encoding frames."""
from pathlib import Path
import argparse, json, os, re, shutil, subprocess
from board_release import check_film, root, qa, ed, get, sha

def marks(log,video,through):
    trace=check_film(log,video,through)
    text=log.read_text('utf-8-sig')
    checkpoints=[(int(n),int(p),int(s)) for n,p,s in re.findall(
        r'PVG_BOARD_FILM frame=(\d+) phase=(-?\d+) lane=-?\d+ state=(\d+)',text)]
    def stage(value):
        return next(n for n,p,s in checkpoints if p==1 and s==value)
    def ride(token):
        event=text.index('PVG_BOARD '+token)
        return int(re.findall(r'PVG_BOARD_FILM frame=(\d+)',text[:event])[-1])
    at=trace['phase_start']
    if through:
        links=trace['connections']
        out=[(0,'T1 · 从 7 号门进入出发大厅'),(ride('T13->T1B stairs'),'国内捷运 · 下行扶梯'),
             (links['T1_B1'],'B1 · T1 西线站厅'),(ride('T1B->S1B train'),'上车 · 开往 S1 卫星厅'),
             (links['S1_B1'],'抵达 S1 · 出站'),(ride('S1B->S12 stairs'),'上行扶梯 · 前往 H 区'),
             (links['S1_H'],'S1 二层 · 走向 H105'),
             (links['H105'],'H105 登机口 · 检票'),(stage(1),'玻璃连廊 · 跟随旅客前行'),
             (stage(2),'登机廊桥 · 走向 C919')]
    else:
        out=[(0,'T1 · 10 号登机口检票'),(stage(1),'连廊 · 跟随旅客下行'),(stage(2),'玻璃廊桥 · 走向 A350')]
    out.extend([(max(out[-1][0]+1,trace['peak_frame']-46),'进入前舱 · 乘务员迎宾'),
                (trace['peak_frame']+78,'客舱 · 沿过道寻找第 6 排'),(at['2'],'6A · 左侧舷窗')])
    if not through:
        out.extend([(at['3'],'选座 · 从 6A 换到 6K'),(at['5'],'6K · 右侧机坪')])
    assert all(b-a>=25 for (a,_),(b,_) in zip(out,out[1:])),out
    assert out[-1][0]<video['frames'] and len(out)>6
    return out

def chapters(exe,name):
    video=get(name);dirpath=root/'Renders'/name
    movie=root/ed/video['name']
    assert sha(movie)==video['sha256'].lower() and sha(root/ed/'Windows/PVGAtlas/Binaries/Win64/PVGAtlas.exe')==video['source'].lower()
    pairs=marks(dirpath/'engine.log',video,name=='ThroughFilm')
    meta=dirpath/'chapters.ffmetadata'
    rendition=dirpath/'chaptered.mp4'
    meta.write_text(';FFMETADATA1\n'+''.join('[CHAPTER]\nTIMEBASE=1/30\nSTART=%d\nEND=%d\ntitle=%s\n'%(f,end,title)
        for (f,title),end in zip(pairs,[i for i,_ in pairs[1:]]+[video['frames']])),'utf8')
    def ff(*args):
        job=subprocess.run([exe,'-hide_banner','-nostdin','-loglevel','error',*map(str,args)],capture_output=True,check=False)
        if job.returncode:raise RuntimeError(job.stderr.decode('utf8','replace')[-400:])
        return job.stdout.decode('utf8','replace')
    def stream(file):
        return ff('-i',file,'-map','0:v:0','-c:v','copy','-f','hash','-hash','sha256','-').strip()
    ff('-y','-i',movie,'-f','ffmetadata','-i',meta,'-map','0:v:0','-an','-c:v','copy','-map_metadata','0','-map_chapters','1','-movflags','+faststart',rendition)
    bitstream=stream(movie)
    assert bitstream.startswith('SHA256=') and stream(rendition)==bitstream
    report=ff('-i',rendition,'-f','ffmetadata','-')
    assert report.count('[CHAPTER]')==len(pairs) and all('title='+key in report for _,key in pairs)
    ff('-xerror','-i',rendition,'-f','null','-')
    backup=dirpath/'before_chapters.mp4'
    if not backup.exists():shutil.copyfile(movie,backup)
    assert stream(backup)==bitstream
    video.update(chapters=[dict(frame=f,seconds=round(f/30,3),label=s) for f,s in pairs],stream_sha256=bitstream.split('=')[1],
                 sha256=sha(rendition).upper(),bytes=rendition.stat().st_size)
    pending=qa/(name+'.incoming')
    pending.write_text(json.dumps(video,indent=2,ensure_ascii=False)+'\n','utf8')
    os.replace(rendition,movie)
    os.replace(pending,qa/(name+'.json'))
    print(name,len(pairs),'chapters and identical video packets',video['bytes'],'bytes')
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('set',choices=['BoardFilm','ThroughFilm'])
    parser.add_argument('--ffmpeg',default='ffmpeg')
    args=parser.parse_args()
    chapters(args.ffmpeg,args.set)
