"""Make the passenger PCM library. Audio/ contains the source recordings.
Rebuild the narration with announcements.ps1 in desktop Windows before running this.
All gain staging and room processing are performed locally on PCM arrays.
"""
from pathlib import Path
import wave, json
import numpy as np
from scipy import signal
ROOT=Path(__file__).resolve().parents[1]
STEMS=ROOT/'Data/Passenger/Audio'
OUT=STEMS.parent
LOG=ROOT/'Survey/Inside'
FS=24000
report={}
def read(path):
    with wave.open(str(path)) as w:
        n=w.getnchannels()
        assert n in (1,2) and w.getsampwidth()==2
        x=np.frombuffer(w.readframes(w.getnframes()),'<i2').reshape(-1,n)/32768.
        if w.getframerate()!=FS:x=signal.resample_poly(x,FS,w.getframerate(),axis=0)
        return x
def export(name,y):
    out=OUT/('S_'+name+'.wav')
    assert not np.isnan(y).any() and np.abs(y).max()<=.994
    z=(y*32767).round().astype('<i2')
    with wave.open(str(out),'wb') as w:
        w.setsampwidth(2);w.setnchannels(y.shape[1]);w.setframerate(FS)
        w.writeframes(z.tobytes())
    report[name]={'seconds':round(len(y)/FS,3),'peak':round(float(abs(y).max()),4),
                  'channels':y.shape[1],'rms':round(float(np.std(y)),5)}
def dynamics(x,rms,lim=.847):
    return np.tanh(x*(rms/np.std(x))/lim)*lim
def loop(x,overlap):
    n=int(FS*overlap)
    k=np.linspace(.0,.5*np.pi,n,endpoint=False)[:,None]
    seam=x[-n:]*np.cos(k)+x[:n]*np.sin(k)
    return np.concatenate((seam,x[n:-n]))
def band(x,lo,hi):
    return signal.sosfilt(signal.butter(3,[lo,hi],btype='band',fs=FS,output='sos'),x,axis=0)
def tapered(x,front=.006,tail=.046):
    a=int(FS*front);b=int(FS*tail)
    x=x.copy()
    x[:a]*=np.linspace(0.,1.,a)[:,None]
    x[-b:]*=np.linspace(1.,0.,b)[:,None]
    return x
def say(name,lang):
    x=read(LOG/'Speech'/(name+'_'+lang+'.wav'))
    seg=np.where(np.abs(x[:,0])>.005)[0]
    x=x[max(0,seg[0]-1425):seg[-1]+2496]
    return tapered(dynamics(band(x,138,7317),.173),.008,.034)
def announce(name):
    rail=name=='rail'
    x=np.concatenate([np.zeros((5124 if rail else 2518,1)),say(name,'zh'),
            np.zeros((12796 if rail else 19380,1)),say(name,'en')])
    # Early speaker reflections, then diffuse hall decay. Rail cars have short reverberation.
    dry=band(x,244 if rail else 201,4850 if rail else 4570)
    out=[]
    for i in range(2):
        t=np.arange(int(FS*(.295 if rail else 1.17)))/FS
        r=np.random.default_rng(818328+i)
        a=r.normal(0.,1.,len(t))*np.exp(-t*(22.4 if rail else 6.84))
        a[:int(FS*(.022 if rail else .047))]=0.
        a=band(a,301,4493)
        a*= (.195 if rail else .487)/np.linalg.norm(a)
        for delay,volume in [(0.,.905),(.034,.262),(.063,.146),(.105,.094),(.197,.07)]:
            a[round((delay+r.uniform(-.001,.001))*FS*(.358 if rail else 1.)) if delay else 0]+=volume
        out.append(signal.fftconvolve(dry[:,0],a))
    y=tapered(dynamics(np.stack(out,axis=1),.138,.887),.038,.075)
    assert not rail or len(y)/FS<10.52
    export('pa_'+name,y)
def prepare():
    for name,record,level,sec in [('crowd','Hall',.126,1.7),('rollers','Belt',.115,1.56)]:
        export(name,dynamics(loop(band(read(STEMS/(record+'.wav')),66,8907),sec),level,.926))
    export('train',tapered(dynamics(band(read(STEMS/'APM.wav')[:int(FS*10.694)],32,8730),.176),.11,.24))
    a=read(STEMS/'Foley.wav').mean(axis=1,keepdims=True)
    for suffix,at in [('stone',2.385),('stone2',3.73),('stone3',6.425),('rubber',8.53),('rubber2',9.745),('rubber3',11.55)]:
        carpet=suffix.startswith('rubber')
        v=a[int((at-.039)*FS):int((at+.313)*FS)]
        v=dynamics(band(v,61,1730 if carpet else 8370),.082,.87)
        w=read(STEMS/('Base_step_rubber.wav' if carpet else 'Base_step_stone.wav'))[:len(v)]
        w=np.concatenate((np.zeros((467,1)),w[:-467]))
        export('step_'+suffix,tapered(dynamics(v*.82+w*.344,.089 if carpet else .103),.005,.136))
    for n in ('welcome','hall','gate','bags','path','rail'):announce(n)
    for name in ('bell','ventilation'):
        a=read(STEMS/('Base_'+name+'.wav'))
        export(name,dynamics(a,.108 if name=='bell' else .067))
    (LOG/'Sounds.json').write_text(json.dumps(report,indent=1),encoding='utf8')
    print('PCM:',len(report),[(k,v['seconds'],v['channels']) for k,v in report.items()])
if __name__=='__main__':prepare()
