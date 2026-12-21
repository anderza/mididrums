"""Generate distinct offline kits from licensed original recordings + original electronic synthesis.
Run from working directory containing kitdata-144.json, avl/, red/, source/web/.
"""
from pathlib import Path
import numpy as np,json,base64,hashlib,tempfile,subprocess
from scipy import signal
SR=32000
base=json.loads(Path('kitdata-144.json').read_text())
notes=[35,36,37,38,40,41,42,43,44,45,46,47,48,49,50,51,52,53,55,57,59]
soft=[36,38,40,42,45,49,51]
def group(n):
 if n in (35,36):return 0
 if n in (37,38,40):return 1
 if n in (41,43,45,47,48,50):return 2
 if n in (42,44,46):return 3
 return 4
def filt(x,lo,hi=None):
 return signal.sosfilt(signal.butter(2,[lo,hi] if hi else lo,btype='bandpass' if hi else 'highpass',fs=SR,output='sos'),x)
def peak(x,f,g,q=1):
 w=2*np.pi*f/SR; A=10**(g/40); a=np.sin(w)/(2*q); c=np.cos(w)
 return signal.lfilter([1+a*A,-2*c,1-a*A],[1+a/A,-2*c,1-a/A],x)
# Each tuple: HP, EQ (frequency, dB), max length, tail constant, peak, drive.
styles={
 'ander-punk-pearl':('avl',[(42,[(105,3),(330,-3),(2700,3)],.42,.21,.88,1.5),(95,[(210,3),(950,2),(4200,3)],.46,.23,.87,1.6),(50,[(155,3),(500,-2),(2700,2)],.62,.35,.83,1.35),(300,[(7000,-2)],.40,.22,.64,1.1),(200,[(4500,-1),(7500,-2)],2.1,.85,.71,1.1)]),
 'ander-punk-ludwig':('red',[(45,[(90,2),(300,-2),(3300,3)],.37,.18,.88,1.55),(100,[(220,1),(900,3),(5200,4)],.43,.18,.87,1.7),(60,[(180,2),(450,-3),(3100,3)],.60,.27,.83,1.4),(350,[(8500,1)],.31,.16,.65,1.15),(220,[(5000,2)],1.8,.7,.70,1.12)]),
 'ander-modern-pearl':('avl',[(40,[(58,5),(230,-5),(4200,5)],.29,.15,.90,1.3),(110,[(190,1),(600,-4),(4800,5)],.30,.14,.86,1.35),(60,[(125,3),(340,-5),(3700,4)],.48,.23,.83,1.25),(400,[(7600,2)],.30,.13,.60,1.05),(220,[(6500,1)],1.65,.7,.69,1.05)]),
 'ander-pop-ludwig':('red',[(37,[(80,2),(270,-3),(2300,-1)],.65,.45,.85,1),(75,[(190,2),(900,-2),(6200,1)],.75,.5,.82,1),(45,[(130,2),(500,-2)],1.05,.67,.79,1),(230,[(6500,-2)],.6,.45,.60,1),(150,[(7400,-2)],2.8,1.55,.66,1)]),
 'ander-pop-pearl':('avl',[(40,[(90,2),(330,-2),(2600,1)],.55,.35,.85,1),(90,[(230,1),(600,-3),(5500,2)],.65,.37,.83,1),(50,[(140,2),(440,-3),(2700,1)],.9,.55,.8,1),(250,[(8500,-1)],.45,.3,.61,1),(160,[(5500,-1)],2.5,1.3,.68,1)])
}
def encode(x,n,src,target):
 x*=target/max(np.max(np.abs(x)),1e-7)
 fade=min(len(x)//4,int(.018*SR));x[-fade:]*=np.linspace(1,0,fade);x[:10]*=np.linspace(0,1,10)
 with tempfile.TemporaryDirectory() as tmp:
  p=Path(tmp)/'s.mp3'
  subprocess.run(['ffmpeg','-v','error','-y','-f','f32le','-ar',str(SR),'-ac','1','-i','pipe:0','-c:a','libmp3lame','-b:a','80k',str(p)],input=x.astype('<f4').tobytes(),check=True)
  b=p.read_bytes()
 h=hashlib.sha256(b).hexdigest()[:16];base['s'][h]=base64.b64encode(b).decode()
 return [h,src*100,0,0,0]
def acoustic(style,n,v):
 folder,params=styles[style];src=({50:48,52:55}.get(n,n) if folder=='avl' else (36 if n==35 else n))
 p=Path(folder)/f"{src}_v{v}.{'wav' if folder=='avl' else 'flac'}"
 raw=subprocess.check_output(['ffmpeg','-v','error','-i',str(p),'-f','f32le','-ac','1','-ar',str(SR),'pipe:1'])
 x=np.frombuffer(raw,dtype='<f4').astype('float64');idx=np.flatnonzero(abs(x)>max(.014*max(abs(x)),.001));x=x[max(0,int(idx[0])-48):]
 hp,eq,length,decay,target,drive=params[group(n)]
 if n in (42,44):length=min(length,.16 if 'punk' in style or 'modern' in style else .24)
 x=filt(x[:int(length*SR)],hp)
 for f,g in eq:x=peak(x,f,g)
 t=np.arange(len(x))/SR;x*=np.exp(-np.maximum(t-.035,0)/decay)
 if drive>1:x=np.tanh(x/max(max(abs(x)),1e-7)*drive)
 return encode(x,n,src,target)
for style in styles:
 base['k'][style]=base['k']['0'].copy();base['l'][style]={}
 for n in notes:base['k'][style][str(n)]=acoustic(style,n,5)
 for n in soft:base['l'][style][str(n)]=acoustic(style,n,3)
 print(style,flush=True)
# Original analog-style drums — no proprietary recording or emulation claims.
for style in ('ander-electro-punch','ander-electro-deep'):
 deep=style.endswith('deep');base['k'][style]=base['k']['21'].copy()
 for n in notes+[39,56]:
  g=group(n); rng=np.random.default_rng(200+n+500*deep)
  length=([1.05,.38,.55,.28,1.4] if deep else [.42,.29,.40,.26,1.25])[g];t=np.arange(int(length*SR))/SR
  if n in (42,44):t=t[:int(.12*SR)]
  noise=rng.normal(0,1,len(t)); hi=filt(noise,3500,12000);mid=filt(noise,900,7500)
  if g==0:
   x=np.sin(2*np.pi*((45 if deep else 58)*t+83*.018*(1-np.exp(-t/.018))))*np.exp(-t/(.30 if deep else .13))+.11*hi*np.exp(-t/.004)
  elif g==1:
   x=.65*mid*np.exp(-t/(.075 if deep else .045))+.6*np.sin(2*np.pi*(175 if deep else 205)*t)*np.exp(-t/.052)
  elif n==39:
   x=mid*sum(np.exp(-np.maximum(t-d,0)/.035)*(t>=d) for d in [0,.012,.023])
  elif n==56:
   x=(np.sin(2*np.pi*543*t)+np.sin(2*np.pi*845*t))*.5*np.exp(-t/.09)
  elif g==2:
   f=82+(n-41)*7;x=np.sin(2*np.pi*(f*t+24*.03*(1-np.exp(-t/.03))))*np.exp(-t/(.19 if deep else .105))+.06*mid*np.exp(-t/.012)
  else:
   metallic=sum(np.sign(np.sin(2*np.pi*f*t)) for f in [311,433,571,701,873,1133])/6
   x=(.7*filt(metallic,4300,13000)+.7*hi)*np.exp(-t/(.12 if n==46 else .045 if g==3 else .42))
  base['k'][style][str(n)]=encode(x,n,n,[.88,.82,.77,.59,.63][g])
 print(style,flush=True)
Path('source/web/kitdata.json').write_text(json.dumps(base,separators=(',',':')))
