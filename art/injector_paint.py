"""Paint the injector's UV atlas, including enamel chips and period decals."""
from pathlib import Path
import math, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

OUT=Path(__file__).resolve().parents[1]/'kit/ChemicalInjector'
OUT.mkdir(exist_ok=True,parents=True)
def font(px):
    for file in (Path(os.environ.get('WINDIR','C:/Windows'))/'Fonts/arialbd.ttf','DejaVuSans-Bold.ttf'):
        try: return ImageFont.truetype(str(file),px)
        except OSError: pass
    return ImageFont.load_default(size=px)

def paint():
    rng=np.random.default_rng(1993)
    sheet=Image.new('RGB',(1024,1024),'#574435')
    # The first two rows are physical surfaces. Rows three and four are decals.
    colors=['#1c6454','#163b34','#d5c7a0','#f0e5c6','#c48e4b','#865928','#454741','#242925',
            '#cf4429','#e9ae26','#2e7892','#659649','#859493','#c6cebd','#935633','#816346']
    def noise(w,h):
        a=rng.integers(0,256,(h,w),dtype=np.uint8)
        return np.asarray(Image.fromarray(a).resize((128,128),Image.Resampling.BICUBIC))[:,:,None]/255.
    def place(i,x):
        sheet.paste(x,((i%8)*128,(i//8)*128))
    for i,base in enumerate(colors):
        col=np.asarray(Image.new('RGB',(1,1),base),float)
        grit=noise(128,128)
        stain=noise(9,9)
        coat=col*(.89+.17*stain)+14*(grit-.5)
        if i==15: coat+=36*(noise(9,93)-.5)
        if i in (0,1,6,12,14):
            scratches=noise(35,112)
            x,y=np.mgrid[0:128,0:128]
            edges=np.clip(1-np.minimum.reduce([x,y,127-x,127-y])/13,0,1)[:,:,None]
            pits=(.30*stain+.25*grit+.22*scratches+.23*edges)
            oxide=np.clip((pits-.565)*13,0,1)
            coat=coat*(1-oxide)+np.array([156,88,44])*(.64+.6*grit)*oxide
            coat+=np.clip((pits-.66)*10,0,1)*70
        place(i,Image.fromarray(np.uint8(coat.clip(0,255))))
    for i in range(4):
        base=colors[i+8]
        label=Image.new('RGB',(128,128),base)
        d=ImageDraw.Draw(label)
        d.rounded_rectangle((6,6,121,121),10,outline='#ffecc5',width=4)
        ink='#21382f' if i==1 else '#fff2d4'
        d.text((64,48),str(i+1),font=font(76),anchor='mm',fill=ink,stroke_width=1)
        word=['FERTILIZER','MILDEW','INSECT','SLUG'][i]
        d.text((64,104),word,font=font(14),anchor='mm',fill=ink)
        a=np.asarray(label,float)*(.87+.15*noise(9,7))+(noise(128,128)-.5)*20
        place(16+i,Image.fromarray(a.clip(0,255).astype('uint8')))
    dial=Image.new('RGB',(128,128),'#efdfbc')
    d=ImageDraw.Draw(dial)
    d.arc((5,5,123,123),135,405,'#232d28',4)
    d.arc((5,5,123,123),322,405,'#bc3021',7)
    for j in range(19):
        t=math.radians(135+15*j)
        xy=lambda r:(64+r*math.cos(t),64+r*math.sin(t))
        d.line((xy(54),xy(40 if j%3==0 else 47)),'#262824',3)
    d.text((64,89),'PSI',font=font(20),fill='#202822',anchor='mm')
    d.line((73,76,39,25),'#b43420',5)
    d.ellipse((56,56,72,72),fill='#262925')
    place(20,dial)
    marks=Image.new('RGB',(128,128),'#e6d6ac')
    d=ImageDraw.Draw(marks)
    for j in range(10):
        d.line((21,10+j*12,106 if j%2==0 else 65,10+j*12),'#544b37',3)
    place(21,marks)
    stripes=Image.new('RGB',(128,128),'#e7ad32')
    d=ImageDraw.Draw(stripes)
    for j in range(-128,128,36):
        d.polygon([(j,0),(j+17,0),(j+145,128),(j+128,128)],fill='#232b25')
    place(22,stripes)
    board=Image.new('RGB',(640,128),'#113f36')
    d=ImageDraw.Draw(board)
    d.rounded_rectangle((3,3,636,124),9,outline='#cdb996',width=5)
    d.text((34,60),'FIELDWORKS',font=font(67),fill='#ffebc7',anchor='lm',stroke_width=1)
    d.text((542,60),'CI-4',font=font(55),fill='#ffa32e',anchor='mm')
    sheet.paste(board,(0,384))
    sheet.save(OUT/'ChemicalInjector.png',optimize=True)

    runtime=OUT.parents[1]/'Fieldworks/42/media/textures/WorldItems'
    runtime.mkdir(parents=True,exist_ok=True)
    (runtime/'FW_ChemicalInjector.png').write_bytes((OUT/'ChemicalInjector.png').read_bytes())
    for finish,loss in [('Scuffed',.33),('Rusty',.75)]:
        atlas=np.array(sheet,dtype=float)
        for i in (0,1,4,5,6,12,13,14):
            y,x=128*(i//8),128*(i%8)
            old=atlas[y:y+128,x:x+128]
            mask=np.clip((noise(15,13)*.7+noise(128,128)*.3-.6+loss*.45)*2,0,1)
            old[:]=old*(1-mask)+mask*([179,162,133] if loss<.5 else [156,75,34])
        Image.fromarray(np.uint8(atlas)).save(runtime/('FW_ChemicalInjector_'+finish+'.png'),optimize=True)

if __name__=='__main__': paint()
