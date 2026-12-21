from pathlib import Path
import json, base64, hashlib, subprocess, tempfile, numpy as np
from scipy import signal
SR=32000
base=json.loads(Path('kitdata-before.json').read_text())
notes=[35,36,37,38,40,41,42,43,44,45,46,47,48,49,50,51,52,53,55,57,59]
source={n:n for n in notes};source.update({50:48,52:55})
softnotes=[36,38,40,42,45,49,51]
processed={}
def pcm(path):
 out=subprocess.run(['ffmpeg','-v','error','-i',str(path),'-f','f32le','-ac','1','-ar',str(SR),'pipe:1'],stdout=subprocess.PIPE,check=True).stdout
 return np.frombuffer(out,dtype='<f4').astype(np.float64)
def peak(x,f,g,q=1):
 w=2*np.pi*f/SR; A=10**(g/40); a=np.sin(w)/(2*q); c=np.cos(w)
 return signal.lfilter([1+a*A,-2*c,1-a*A],[1+a/A,-2*c,1-a/A],x)
def hi_pass(x,f):
 return signal.sosfilt(signal.butter(2,f,fs=SR,btype='highpass',output='sos'),x)
def group(n):
 if n in (35,36):return 'kick'
 if n in (37,38,40):return 'snare'
 if n in (41,43,45,47,48,50):return 'tom'
 if n in (42,44,46):return 'hat'
 return 'cym'
settings={
 'rock':{'kick':(33,[(72,2.5,0.9),(280,-2.0,1),(3000,1.5,1)],.82,.78,.89),
 'snare':(75,[(190,1.8,1),(750,-1.5,1),(4400,1.2,1)],1.12,.94,.86),
 'tom':(40,[(135,1.5,0.8),(340,-2.2,1),(2900,1.0,1)],1.5,1.05,.83),
 'hat':(180,[(6800,-1.8,0.8)],.9,1.0,.64),
 'cym':(125,[(6000,-1.2,1)],3.4,2.3,.73)},
 'modern':{'kick':(38,[(67,2.0,0.9),(230,-4.5,1),(3800,3.4,1)],.43,.24,.89),
 'snare':(90,[(205,2.0,1),(540,-3.0,1),(4300,2.6,1)],.64,.36,.86),
 'tom':(48,[(118,1.7,0.8),(310,-3.5,1),(3300,2.6,1)],.87,.49,.82),
 'hat':(250,[(6700,-2.2,0.8)],.65,.38,.60),
 'cym':(170,[(4600,-1.4,1),(8600,-1.3,0.7)],2.85,1.25,.70)}}
def process(mode,n,vel):
 src=source[n]; path=Path(f'avl/{src}_v{vel}.wav'); x=pcm(path); g=group(n)
 # Remove leading recording silence, preserve 2 ms before the initial transient.
 pk=np.max(np.abs(x)); found=np.flatnonzero(np.abs(x)>max(pk*.018,.002)); offset=max(0,int(found[0])-64) if len(found) else 0
 x=x[offset:]
 high,eq,length,decay,target=settings[mode][g]
 if n in (42,44):length=min(length,.26 if mode=='rock' else .19)
 x=x[:round(length*SR)];x=hi_pass(x,high)
 for f,db,q in eq:x=peak(x,f,db,q)
 t=np.arange(len(x))/SR
 # The dry Modern kit is shaped offline, so it does not add audio nodes on the phone.
 if g in ('kick','snare','tom') or mode=='modern':
  x*=np.exp(-np.maximum(t-.055,0)/decay)
 if mode=='modern' and g in ('kick','snare','tom'):x*=1+.15*np.exp(-t/.018)
 fade=min(len(x)//4,round(SR*.025));x[-fade:]*=np.linspace(1,0,fade)
 head=min(12,len(x));x[:head]*=np.linspace(0,1,head)
 # Soft layer is normalized too; MIDI velocity controls the loudness, not double gain.
 x*=target/max(np.max(np.abs(x)),1e-6)
 # fixed clipping cap before encoding
 x=np.clip(x,-.95,.95)
 raw=x.astype('<f4').tobytes()
 with tempfile.TemporaryDirectory() as td:
  sample=Path(td)/'sample.mp3'
  subprocess.run(['ffmpeg','-y','-v','error','-f','f32le','-ar',str(SR),'-ac','1','-i','pipe:0','-c:a','libmp3lame','-b:a','80k',str(sample)],input=raw,check=True)
  mp3=sample.read_bytes()
 key=hashlib.sha256(mp3).hexdigest()[:16]
 base['s'][key]=base64.b64encode(mp3).decode()
 processed[mode,n,vel]=x
 # MIDI mapping, with matched-source pitches for aliased tom/china.
 return [key,src*100,0,0,0]
base['l']={}
for mode,old in [('rock','16'),('modern','11')]:
 key='ander-'+mode
 base['k'][key]=base['k'][old].copy()
 base['l'][key]={}
 for n in notes:
  base['k'][key][str(n)]=process(mode,n,5)
 for n in softnotes:
  base['l'][key][str(n)]=process(mode,n,3)
# Include exactly the actual samples used by the two updated presets.
Path('source/web/kitdata.json').write_text(json.dumps(base,separators=(',',':')))
print('banks',len(base['k']),'samples',len(base['s']),'size',Path('source/web/kitdata.json').stat().st_size)
# Original four-bar groove, two mixes from the new actual processed samples. Not a browser recording.
def demo(mode,bpm,path):
 b=60/bpm; signals=np.zeros((int((16*b+3.5)*SR),2))
 rng=np.random.default_rng(42)
 for bar in range(4):
  hits=[(0,49,108)] if bar in [0,2] else []
  hits += [(j/2,42 if bar<2 else 51,100 if j%2==0 else 77) for j in range(8)]
  hits += [(j,36,v) for j,v in [(0,118),(1.5,95),(2,110),(2.75,106)]]
  hits += [(1,38,117),(3,38,112)]
  if bar==3:hits += [(3.25,48,108),(3.5,45,104),(3.75,41,119)]
  for beat,n,v in hits:
   x=processed[mode,n,3 if v<88 and (mode,n,3) in processed else 5]
   g=(v/127)**1.7*(.6 if group(n) in ('hat','cym') else 1)
   pan={42:-.35,49:-.45,51:.42,48:-.1,45:.18,41:.4,38:-.1}.get(n,0)
   k=int((bar*4+beat)*b*SR); L=min(len(x),len(signals)-k)
   signals[k:k+L,:]+=x[:L,None]*g*np.array([np.sqrt((1-pan)/2),np.sqrt((1+pan)/2)])
 # soft saturation for listening, avoid peak clipping
 signals=np.tanh(signals*1.0);signals*=.92/max(np.max(np.abs(signals)),1e-6)
 subprocess.run(['ffmpeg','-y','-v','error','-f','f32le','-ar',str(SR),'-ac','2','-i','pipe:0','-c:a','libmp3lame','-b:a','128k',path],input=signals.astype('<f4').tobytes(),check=True)
demo('rock',112,'ZADrums-Rock-Demo.mp3');demo('modern',112,'ZADrums-Modern-Demo.mp3')
