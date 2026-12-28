"""Master original sound effects, or validate the six packaged game cues."""
from pathlib import Path
import wave, sys
import numpy as np

MEDIA=Path(__file__).resolve().parents[1]/'Fieldworks/42/media'
OUT=MEDIA/'sound'
RATE=24000
CUTS={'PowerTiller':[(1.32,1.55),(2.40,3.72),(5.62,6.06)],
      'BagMower':[(1.29,1.47),(2.03,3.11),(4.11,4.46)]}

def read(path):
    with wave.open(str(path),'rb') as f:
        assert f.getsampwidth()==2 and f.getframerate() in (RATE,2*RATE)
        a=np.frombuffer(f.readframes(f.getnframes()),'<i2').reshape(-1,f.getnchannels())
        ratio=f.getframerate()//RATE
        return a[:len(a)//ratio*ratio].reshape(-1,ratio*a.shape[1]).mean(axis=1)/32768

def master(audio,cut,loop):
    a=audio[round(cut[0]*RATE):round(cut[1]*RATE)].copy()
    a-=a.mean()
    if loop:
        n=round(.09*RATE)
        # The file starts at a[n]. Its tail crossfades into a[0:n], so
        # replay steps from the original sample n-1 directly into sample n.
        w=np.sin(np.linspace(0,np.pi/2,n))**2
        a[-n:]=a[-n:]*(1-w)+a[:n]*w
        a=a[n:]
    else:
        n=int(RATE*.016)
        a[:n]*=np.linspace(0,1,n)
        a[-4*n:]*=np.linspace(1,0,4*n)
    a*=min(.79/np.max(np.abs(a)),.162/np.sqrt(np.mean(a*a)))
    return np.rint(a*32767).astype('<i2')

def script():
    rows=['module Base','{']
    for tool in CUTS:
        for cue in ['Start','Run','Stop']:
            name='FW_'+tool+cue
            rows.append(f"""    sound {name}
    {{
        category = Object,
        loop = {str(cue=="Run").lower()},
        is3D = true,
        clip
        {{
            file = media/sound/{name}.wav,
            distanceMin = 2,
            distanceMax = {32 if tool=='PowerTiller' else 26},
            volume = {'0.80' if tool=='PowerTiller' else '0.56'},
        }}
    }}""")
    return '\n'.join(rows+['}',''])

def verify():
    assert (MEDIA/'scripts/Fieldworks_Sounds.txt').read_text()==script()
    seen=set()
    for kind in CUTS:
        for cue in ('Start','Run','Stop'):
            path=OUT/f'FW_{kind}{cue}.wav'
            a=read(path)
            assert .12*RATE<len(a)<1.5*RATE and np.max(np.abs(a))<.81,path
            assert .035<np.mean(a*a)**.5<.18 and a.tobytes() not in seen,path
            seen.add(a.tobytes())
            if cue=='Run':
                assert abs(a[-1]-a[0])<np.percentile(abs(np.diff(a)),99.99),path
            else: assert a[-1]==a[0]==0,path
    print("PASS six mono motor cues, registrations, fades, peaks and loop boundaries")

if __name__=='__main__':
    if len(sys.argv)>1:
        assert len(sys.argv)==3,"Supply a tiller WAV followed by a mower WAV"
        OUT.mkdir(exist_ok=True)
        for tool,source in zip(CUTS,sys.argv[1:]):
            audio=read(source)
            for cue,cut in zip(('Start','Run','Stop'),CUTS[tool]):
                with wave.open(str(OUT/f'FW_{tool}{cue}.wav'),'wb') as f:
                    f.setparams((1,2,RATE,0,'NONE','not compressed'))
                    f.writeframes(master(audio,cut,cue=='Run').tobytes())
        (MEDIA/'scripts/Fieldworks_Sounds.txt').write_text(script())
    verify()
