"""Offline level-matched set comparison; not a live recording of WebAudio output."""
from pathlib import Path
import json,base64,subprocess,numpy as np
from functools import lru_cache
SR=32000
base=json.loads(Path('source/web/kitdata.json').read_text())
banks=['ander-punk-pearl','ander-punk-ludwig','ander-modern','ander-modern-pearl','ander-pop-ludwig','ander-pop-pearl','ander-electro-deep','ander-electro-punch']
@lru_cache(None)
def decode(h):
 raw=subprocess.check_output(['ffmpeg','-v','error','-i','pipe:0','-f','f32le','-ac','1','-ar',str(SR),'pipe:1'],input=base64.b64decode(base['s'][h]))
 return np.frombuffer(raw,dtype='<f4')
beat=60/132;segments=[]
for bank in banks:
 mix=np.zeros((int((8*beat+1.1)*SR),2))
 for bar in range(2):
  hits=[(0,49,100)]+[(i/2,42 if i<6 else 51,86 if i%2 else 105) for i in range(8)]+[(t,36,v) for t,v in [(0,118),(1.5,105),(2,112),(2.75,98)]]+[(1,38,116),(3,38,112)]
  if bar==1:hits.extend([(3.25,48,105),(3.5,45,105),(3.75,41,115)])
  for t,n,v in hits:
   z=(base['l'].get(bank,{}).get(str(n)) if v<88 else None) or base['k'][bank][str(n)]
   x=decode(z[0]);start=int((bar*4+t)*beat*SR);L=min(len(x),len(mix)-start);pan={42:-.3,49:-.45,51:.4,48:-.1,45:.15,41:.4}.get(n,0)
   g=(v/127)**1.7*(.57 if n in (42,49,51) else 1)
   mix[start:start+L]+=x[:L,None]*g*np.array([(1-pan)**.5,(1+pan)**.5])*.707
 mix=np.tanh(mix);mix*=.9/max(np.max(abs(mix)),1e-7)
 fade=int(.1*SR);mix[-fade:]*=np.linspace(1,0,fade)[:,None];segments.append(mix);segments.append(np.zeros((int(.35*SR),2)))
full=np.concatenate(segments)
subprocess.run(['ffmpeg','-v','error','-y','-f','f32le','-ar',str(SR),'-ac','2','-i','pipe:0','-c:a','libmp3lame','-b:a','128k','ZADrumsMidi-1.45-Kit-Comparison.mp3'],input=full.astype('<f4').tobytes(),check=True)
print('order: '+', '.join(banks));print('step',len(segments[0])/SR+.35)
