"""Deterministic wear painted into the six native swatch atlases. No new UVs."""
from pathlib import Path
from PIL import Image
import numpy as np

MEDIA=Path(__file__).resolve().parents[1]/'Fieldworks/42/media'
TEXTURE=MEDIA/'textures/WorldItems'
TOOLS=('PowerTiller','BagMower','WheelHoe','BedRoller','RowDibbler','SprayLine')
SERVICES={'Mower':'BagMower','Catcher':'BagMower','Stake':'SprayLine','Reel':'SprayLine'}

def weather(kind,seed):
    rng=np.random.default_rng(seed)
    original=np.asarray(Image.open(TEXTURE/f'FW_{kind}.png'),float)
    def noise(w,h):
        n=Image.fromarray(rng.integers(0,256,(h,w),dtype=np.uint8)).resize((256,512),Image.Resampling.BICUBIC)
        return np.asarray(n,dtype=float)[:,:,None]/255
    pits=noise(256,512)
    scratches=noise(25,385)
    oxide=noise(42,95)*.48+noise(100,168)*.22+pits*.3
    # Black handles, engine fins and tires collect dust but never turn orange.
    brightness=original[:,165:166].max(axis=2,keepdims=True)
    metal=np.clip((brightness-58)/48,0,1)
    ramp=original.max(axis=2,keepdims=True)/np.maximum(1,brightness)
    chips=np.clip((scratches*.45+pits*.55-.67)*7,0,1)*metal
    grey=original.mean(axis=2,keepdims=True)
    primer=np.array([192,180,151])*ramp
    rubbed=original*.70+grey*.19+7+pits*6
    scuffed=rubbed*(1-.77*chips)+primer*.77*chips
    patina=np.clip((oxide-.38)*4.2,0,1)*metal
    rust=np.array([159,74,34])*ramp*(.6+.66*scratches)
    faded=original*.46+grey*.27+12+pits*10
    rusty=faded*(1-patina)+rust*patina
    rusty=rusty*(1-.4*chips)+.4*chips*primer
    for name,atlas in [('Scuffed',scuffed),('Rusty',rusty)]:
        Image.fromarray(atlas.clip(0,255).astype('uint8')).save(TEXTURE/f'FW_{kind}_{name}.png',optimize=True)

def bindings():
    for kind in TOOLS[:-1]:
        for tag in ('Drive','Held'):
            yield f'FW_{tag}_{kind}',kind,False
    yield 'FW_Carry_PowerTiller','PowerTiller',True
    for i in range(1,6):
        yield f'FW_Carry_PowerTiller_{i}','PowerTiller',True
        yield f'FW_Frame_PowerTiller_{i}','PowerTiller',True
    for service,kind in SERVICES.items():
        yield 'FW_Service_'+service,kind,False
    for kind in TOOLS[:2]:
        for i in range(1,17):
            yield f'FW_Roll_{kind}_{i}',kind,True

def definitions():
    rows=['module Base','{']
    for model,kind,roll in bindings():
        for suffix in ('','_Scuffed','_Rusty'):
            if not roll and not suffix: continue
            rows += [f'    model {model}{suffix}','    {',f'        mesh = Static/{model},',
                     f'        texture = WorldItems/FW_{kind}{suffix},','        scale = 1.0,','    }']
    return '\n'.join(rows+['}',''])

if __name__=='__main__':
    for i,kind in enumerate(TOOLS):
        weather(kind,i+1988)
    (MEDIA/'scripts/Fieldworks_Finishes.txt').write_text(definitions(),encoding='utf8')
    print("Painted 12 wear atlases and linked 157 held-model variants.")
