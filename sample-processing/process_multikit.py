"""Generate 15 curated acoustic variants using fresh velocity 2/4 AVL recordings,
plus two original synthesized electronic variants. Requires raw/map.json and FLACs
from https://github.com/studiorack/avl-drumkits, and kitdata-145.json.
"""
from pathlib import Path
import json,base64,hashlib,subprocess,concurrent.futures, functools, tempfile, numpy as np
from scipy import signal
SR=32000
base=json.loads(Path('kitdata-145.json').read_text())
mapping=json.loads(Path('raw/map.json').read_text())
notes=[35,36,37,38,39,40,41,42,43,44,45,46,47,48,49,50,51,52,53,54,55,56,57,59]
soft=[36,38,40,41,42,45,49,51]
def group(n):
 if n in (35,36):return 0
 if n in (37,38,39,40):return 1
 if n in (41,43,45,47,48,50):return 2
 if n in (42,44,46):return 3
 return 4
# sources by group (0=Pearl,1=Ludwig), semitone tuning of shells, decay seconds,
# attack boost amount, LP for cymbals, stereo room added by app, saturation drive.
profiles={
 'std-natural':([0,1,0,1,1],[0,0,0],[.65,.65,.75,.30,1.35],.03,12500,1.0),
 'std-compact':([0,0,0,0,0],[1,2,1],[.25,.24,.38,.14,.62],.17,11000,1.1),
 'std-vintage':([1,0,1,1,0],[-2,-3,-2],[.52,.52,.75,.20,1.1],-.02,7800,1.17),
 'rock-arena':([1,1,1,0,1],[-2,-1,-2],[.67,.65,.90,.26,1.65],.12,12500,1.17),
 'rock-garage':([0,1,0,0,0],[0,2,0],[.32,.28,.42,.16,.9],.30,9300,1.65),
 'rock-hard':([0,1,1,1,1],[-1,1,-1],[.41,.38,.56,.22,1.22],.32,11700,1.4),
 'punk-hardcore':([0,1,0,0,1],[1,3,1],[.18,.18,.26,.10,.63],.46,12300,1.65),
 'punk-melodic':([1,0,0,1,0],[0,1,0],[.32,.32,.45,.17,.9],.23,11800,1.25),
 'punk-basement':([0,0,1,1,0],[-2,-2,-1],[.26,.38,.52,.19,.78],.34,7800,1.9),
 'modern-djent':([1,0,1,0,1],[-3,3,-2],[.18,.20,.23,.12,.85],.55,13000,1.4),
 'modern-progressive':([0,1,1,1,0],[0,1,2],[.28,.28,.44,.15,1.0],.35,12500,1.18),
 'modern-industrial':([1,1,0,0,1],[-4,-1,-3],[.22,.19,.3,.10,.65],.50,10500,1.85),
 'pop-radio':([0,1,0,1,0],[-1,0,0],[.38,.37,.52,.18,1.12],.20,12000,1.12),
 'pop-indie':([1,0,1,0,0],[-2,-2,-1],[.43,.46,.65,.24,1.06],.03,8800,1.2),
 'pop-soft':([0,1,0,0,1],[1,1,1],[.33,.33,.46,.16,.85],-.03,10500,1.0)
}
def filt(x,lo,hi):
 return signal.sosfilt(signal.butter(2,[lo,hi],btype='bandpass',fs=SR,output='sos'),x)
def peak(x,f,g,q=1):
 w=2*np.pi*f/SR; A=10**(g/40);a=np.sin(w)/(2*q);c=np.cos(w)
 return signal.lfilter([1+a*A,-2*c,1-a*A],[1+a/A,-2*c,1-a/A],x)
@functools.lru_cache(None)
def decode(name):
 r=subprocess.run(['ffmpeg','-v','error','-i',str(Path('raw')/name),'-f','f32le','-ac','1','-ar',str(SR),'pipe:1'],stdout=subprocess.PIPE,check=True)
 x=np.frombuffer(r.stdout,dtype='<f4').astype(np.float64)
 pk=max(abs(x));idx=np.flatnonzero(abs(x)>max(.009*pk,.0005))
 return x[max(0,int(idx[0])-45):].copy()
def source_note(n):
 return {35:36,48:62,50:61,52:60}.get(n,n)
def make(style,n,layer):
 sources,tune,decays,attack,lp,drive=profiles[style];g=group(n);src=source_note(n);side=sources[g]
 name=mapping[str(side)].get(f'{src}_{layer}') or mapping[str(side)][f'{src}_4']
 x=decode(name).copy()
 shift=tune[g] if g<3 else 0
 if n==35:shift-=1
 if shift:
  ratio=2**(shift/12);x=np.interp(np.arange(0,len(x)-1,ratio),np.arange(len(x)),x)
 decay=decays[g];limit=([1.0,.95,1.3,.6,2.25][g])
 if n in (42,44):limit=min(limit,.23)
 x=x[:int(limit*SR)];x=filt(x,[32,85,48,260,140][g],lp if g>=3 else 13500)
 if g<3:
  x=peak(x,[70,195,130][g],1.5+(1.5 if shift<0 else 0))
  x=peak(x,[290,520,360][g],-1.5-attack*4)
  x=peak(x,[3300,4200,2800][g],attack*9)
 t=np.arange(len(x))/SR;x*=np.exp(-np.maximum(t-.035,0)/decay)*(1+attack*np.exp(-t/.012))
 if drive>1:x=np.tanh(x/max(max(abs(x)),1e-7)*drive)
 return encode(x,n,[.88,.84,.80,.62,.68][g])
def encode(x,n,target):
 x=np.asarray(x).copy()
 x*=target/max(np.max(abs(x)),1e-7)
 f=min(len(x)//4,int(.015*SR));x[-f:]*=np.linspace(1,0,f);x[:10]*=np.linspace(0,1,10)
 with tempfile.TemporaryDirectory() as td:
  path=Path(td)/'sample.mp3'
  subprocess.run(['ffmpeg','-v','error','-y','-f','f32le','-ar',str(SR),'-ac','1','-i','pipe:0','-c:a','libmp3lame','-b:a','64k',str(path)],input=x.astype('<f4').tobytes(),check=True)
  b=path.read_bytes()
 h=hashlib.sha256(b).hexdigest()[:16]
 return [h,n*100,0,0,0],base64.b64encode(b).decode()
def electronic(style,n):
 g=group(n);industrial=style=='electro-industrial';rng=np.random.default_rng(9400+n+industrial*1000)
 L=[.56,.32,.48,.25,1.22][g];t=np.arange(int(L*SR))/SR
 if n in (42,44):t=t[:int(.10*SR)]
 noise=rng.normal(0,1,len(t));hi=filt(noise,3500,12000);mid=filt(noise,750,8000)
 if g==0:
  f=47 if industrial else 60
  x=np.sin(2*np.pi*(f*t+120*.016*(1-np.exp(-t/.016))))*np.exp(-t/(.21 if industrial else .10))
  x+=.18*hi*np.exp(-t/.007)
 elif n==39:x=mid*sum(np.exp(-np.maximum(t-d,0)/.033)*(t>=d) for d in [0,.012,.025,.039])
 elif n==56:x=(np.sin(2*np.pi*613*t)+np.sin(2*np.pi*903*t))*.5*np.exp(-t/.10)
 elif g==1:
  x=.8*mid*np.exp(-t/(.085 if industrial else .045))+.65*np.sin(2*np.pi*185*t+(.95 if industrial else .18)*np.sin(2*np.pi*91*t))*np.exp(-t/.045)
 elif g==2:
  f=78+(n-41)*9;x=np.sin(2*np.pi*(f*t+32*.02*(1-np.exp(-t/.02)))+(1.1 if industrial else .1)*np.sin(2*np.pi*117*t))*np.exp(-t/.14)+.045*mid*np.exp(-t/.012)
 else:
  metallic=sum(np.sign(np.sin(2*np.pi*f*t)) for f in [317,457,593,719,911,1171])/6
  x=(.65*filt(metallic,4100,12500)+.8*hi)*np.exp(-t/(.13 if n==46 else .043 if g==3 else .39))
 if industrial:x=np.tanh(2.1*x)
 return encode(x,n,([.72,.61,.61,.44,.46] if industrial else [.89,.82,.77,.59,.64])[g])
for style in profiles:
 bank='ander-'+style
 # Preserve the complete MIDI percussion map, replacing the actual drum instruments.
 base['k'][bank]=base['k']['0'].copy();base['l'][bank]={}
 tasks=[(n,4) for n in notes]+[(n,2) for n in soft]
 with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
  for (n,v),(zone,b64) in zip(tasks,ex.map(lambda x:make(style,*x),tasks)):
   base['s'][zone[0]]=b64;base['k' if v==4 else 'l'][bank][str(n)]=zone
 print(bank,flush=True)
for style in ['electro-snap','electro-industrial']:
 bank='ander-'+style;base['k'][bank]=base['k']['21'].copy()
 with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
  for n,(zone,b64) in zip(notes,ex.map(lambda n: electronic(style,n),notes)):
   base['s'][zone[0]]=b64;base['k'][bank][str(n)]=zone
 print(bank,flush=True)
Path('src/web/kitdata.json').write_text(json.dumps(base,separators=(',',':')))
