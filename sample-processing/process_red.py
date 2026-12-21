from pathlib import Path
import numpy as np,json,base64,hashlib,tempfile,subprocess,re
from scipy import signal
SR=32000
# Read the actual supplied 1.43 preview as authoritative for the base banks.
attached=Path('upload/ZADrumsMidi-1.43-New-Drums-Preview.html').read_text()
base=json.loads(re.search(r'(?m)^const KITDATA = (.*?);\n',attached)[1])
assert base==json.loads(Path('kitdata-143.json').read_text())
notes=[35,36,37,38,40,41,42,43,44,45,46,47,48,49,50,51,52,53,55,57,59]
softnotes=[36,38,40,42,45,49,51]
old_mod={z[0] for z in [*base['k']['ander-modern'].values(),*base['l']['ander-modern'].values()]}
processed={}
def peak(x,f,g,q=1):
 w=2*np.pi*f/SR; A=10**(g/40); a=np.sin(w)/(2*q); c=np.cos(w)
 return signal.lfilter([1+a*A,-2*c,1-a*A],[1+a/A,-2*c,1-a/A],x)
def filt(x,lo,hi=None):
 if hi is None:return signal.sosfilt(signal.butter(2,lo,btype='highpass',fs=SR,output='sos'),x)
 return signal.sosfilt(signal.butter(2,[lo,hi],btype='bandpass',fs=SR,output='sos'),x)
def group(n):
 if n in (35,36):return 'kick'
 if n in (37,38,40):return 'snare'
 if n in (41,43,45,47,48,50):return 'tom'
 if n in (42,44,46):return 'hat'
 return 'cym'
params={
 'kick':(43,[(65,3,1),(175,-3.5,.9),(370,-6,1),(3800,6.5,1)],.25,.12,.90),
 'snare':(110,[(205,2,1),(450,-4,1),(1300,-2,1),(3600,5,1),(7200,2,1)],.33,.13,.86),
 'tom':(55,[(110,2,1),(340,-5,1),(3500,4,1)],.46,.20,.82),
 'hat':(350,[(3200,-2,1),(8500,2,1)],.35,.17,.64),
 'cym':(220,[(3500,-1,1),(6500,1.5,1)],1.9,.85,.70)}
def process(n,v):
 g=group(n);src=36 if n==35 else n;fn=Path(f'red/{src}_v{v}.flac')
 raw=subprocess.run(['ffmpeg','-v','error','-i',str(fn),'-f','f32le','-ac','1','-ar',str(SR),'pipe:1'],stdout=subprocess.PIPE,check=True).stdout
 x=np.frombuffer(raw,dtype='<f4').astype(np.float64)
 peak0=np.max(np.abs(x)); ix=np.flatnonzero(np.abs(x)>max(.014*peak0,.001));x=x[max(0,int(ix[0])-48):]
 hp,eq,maxlen,decay,target=params[g]
 if n in (42,44):maxlen=.15
 x=x[:round(maxlen*SR)];x=filt(x,hp)
 for f,db,q in eq:x=peak(x,f,db,q)
 t=np.arange(len(x))/SR
 # Offline shaping: separate from the open-room rock kit.
 if g in ('kick','snare','tom'):
  x*=np.exp(-np.maximum(t-.025,0)/decay)*(1+.27*np.exp(-t/.012))
 elif g=='hat' or g=='cym':
  x*=np.exp(-np.maximum(t-.04,0)/decay)
 if g=='kick':
  # Original synthesized attack and short low punch, mixed into the recorded Ludwig.
  rng=np.random.default_rng(120+n+v)
  noise=filt(rng.normal(0,1,len(t)),2200,6700); noise/=max(np.max(np.abs(noise)),1e-6)
  sub=np.sin(2*np.pi*(58*t+45*.011*(1-np.exp(-t/.011))))*np.exp(-t/.043)
  scale=max(np.max(np.abs(x)),1e-6)
  x+=scale*(.13*noise*np.exp(-t/.0035)+.15*sub)
 # Tighter snare with a little higher resonant crack and less ring.
 if g=='snare' and n!=37:
  noise=filt(np.random.default_rng(400+n+v).normal(0,1,len(t)),1700,8200);noise/=max(np.max(np.abs(noise)),1e-6)
  x+=.085*np.max(np.abs(x))*noise*np.exp(-t/.017)
 fade=min(len(x)//4,round(.015*SR));x[-fade:]*=np.linspace(1,0,fade);x[:12]*=np.linspace(0,1,12)
 x*=target/max(np.max(np.abs(x)),1e-6);x=np.clip(x,-.95,.95)
 with tempfile.TemporaryDirectory() as td:
  sample=Path(td)/'sample.mp3'
  subprocess.run(['ffmpeg','-y','-v','error','-f','f32le','-ar',str(SR),'-ac','1','-i','pipe:0','-c:a','libmp3lame','-b:a','80k',str(sample)],input=x.astype('<f4').tobytes(),check=True)
  mp3=sample.read_bytes()
 key=hashlib.sha256(mp3).hexdigest()[:16];base['s'][key]=base64.b64encode(mp3).decode();processed[n,v]=x
 return [key,src*100,0,0,0]
for n in notes:base['k']['ander-modern'][str(n)]=process(n,5)
for n in softnotes:base['l']['ander-modern'][str(n)]=process(n,3)
# Drop only obsolete Modern samples no longer referenced by any bank.
still={z[0] for bank in list(base['k'].values())+list(base['l'].values()) for z in bank.values()}
for h in old_mod-still:base['s'].pop(h,None)
Path('source/web/kitdata.json').write_text(json.dumps(base,separators=(',',':')))
print('new modern',len(notes),'hard zones,',len(softnotes),'medium zones; bank bytes',Path('source/web/kitdata.json').stat().st_size)
# Same groove and tempo as earlier demo, to make comparison meaningful.
b=60/112; mix=np.zeros((int((16*b+3.5)*SR),2))
for bar in range(4):
 hits=[(0,49,108)] if bar in (0,2) else []
 hits += [(j/2,42 if bar<2 else 51,100 if j%2==0 else 77) for j in range(8)]
 hits += [(j,36,v) for j,v in [(0,118),(1.5,95),(2,110),(2.75,106)]]
 hits += [(1,38,117),(3,38,112)]
 if bar==3:hits += [(3.25,48,108),(3.5,45,104),(3.75,41,119)]
 for beat,n,v in hits:
  x=processed[n,3 if v<88 and (n,3) in processed else 5]
  vol=(v/127)**1.7*(.6 if group(n) in ('hat','cym') else 1)
  pan={42:-.35,49:-.45,51:.42,48:-.1,45:.18,41:.4,38:-.1}.get(n,0)
  k=int((bar*4+beat)*b*SR);L=min(len(x),len(mix)-k)
  mix[k:k+L]+=x[:L,None]*vol*np.array([np.sqrt((1-pan)/2),np.sqrt((1+pan)/2)])
mix=np.tanh(mix);mix*=.92/max(np.max(np.abs(mix)),1e-6)
subprocess.run(['ffmpeg','-y','-v','error','-f','f32le','-ar',str(SR),'-ac','2','-i','pipe:0','-c:a','libmp3lame','-b:a','128k','ZADrums-Modern-Metal-Demo.mp3'],input=mix.astype('<f4').tobytes(),check=True)
