"""Typeset the equipment sheet and produce Build 42 UI assets from the Blender renders.
Run after build.py under desktop Python with Pillow and NumPy.
"""
import os
from pathlib import Path
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps, ImageEnhance

ART = Path(__file__).resolve().parent
MOD = ART.parent / "Fieldworks"
DOCS = ART.parent / "docs"
DOCS.mkdir(exist_ok=True)
FONTS = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
PAPER, INK, PALE, RED, GOLD = "#f5edd9", "#123e34", "#bdb8a1", "#c24a25", "#f6b23a"
GEAR = [
    ("PowerTiller", "Power Tiller", "Breaks soil into furrows.", "GAS", .36, .83, .68),
    ("BagMower", "Bagging Mower", "Collects grass as you cut.", "GAS", .39, .82, .78),
    ("SprayLine", "Sprinkler Line", "Waters up to eight plots.", "WATER", .50, .77, .86),
    ("BedRoller", "Seedbed Roller", "Prepares furrows for planting.", "MANUAL", .35, .84, .70),
    ("RowDibbler", "Single-Row Dibbler", "Plants one seed per furrow.", "MANUAL", .19, .88, .38),
    ("WheelHoe", "Wheel Hoe", "Pulls weeds around crops.", "MANUAL", .22, .86, .44),
]
SCALE = 2
resample = Image.Resampling.LANCZOS

@lru_cache(None)
def font(family, size):
    try:
        return ImageFont.truetype(str(FONTS/(family+".ttf")), size*SCALE)
    except OSError:
        return ImageFont.truetype("DejaVuSans-Bold.ttf", size*SCALE)

def start(w,h):
    global im,d
    im=Image.new("RGB",(w*SCALE,h*SCALE),PAPER)
    d=ImageDraw.Draw(im)

def ink(x,y,words,family,size,color=INK,align="lt",width=None,spacing=0):
    ft=font(family,size)
    while width and ft.getlength(words)+spacing*(len(words)-1)*SCALE>width*SCALE:
        size-=1
        ft=font(family,size)
    if spacing:
        advance=0
        if align[0]=="r": x-=sum(ft.getlength(c)/SCALE+spacing for c in words)-spacing
        for c in words:
            d.text(((x+advance)*SCALE,y*SCALE),c,font=ft,anchor="lt",fill=color)
            advance+=ft.getlength(c)/SCALE+spacing
    else:
        d.text((x*SCALE,y*SCALE),words,font=ft,anchor=align,fill=color)

def rect(x,y,r,b,color):
    d.rectangle(tuple(round(a*SCALE) for a in (x,y,r,b)),fill=color)

def emblem(x,y,w):
    # Sun rising over splayed crop rows, cut into the same rectangular block.
    def p(a,b):return (round((x+a*w)*SCALE),round((y+b*w)*SCALE))
    d.pieslice([p(.12,.03),p(.88,.79)],180,360,fill=GOLD)
    for a,b,c,e,col in [
        (0,.21,0,.04,PAPER),(.25,.39,.105,.255,PAPER),(.43,.57,.36,.64,"#ed6636"),
        (.61,.75,.745,.895,PAPER),(.79,1,.96,1,PAPER)]:
        d.polygon([p(a,.47),p(b,.47),p(e,.84),p(c,.84)],fill=col)

def finish(path,width):
    out=im.resize((width,round(width*im.height/im.width)),resample)
    data=np.asarray(out).astype("int16")
    rng=np.random.default_rng(93)
    data+=np.rint(rng.normal(0,2.4,(*data.shape[:2],1))).astype("int16")
    output=Image.fromarray(np.clip(data,0,255).astype("uint8"))
    output.save(path, optimize=True)
    return output

def render(key):
    art=Image.open(ART/"cache"/(key+".png")).convert("RGBA")
    return art.crop(art.getchannel("A").getbbox())

def place(tool,cx,bottom,w,h):
    key,_,_,_,rx,ry,rw=tool
    part=ImageOps.contain(render(key),(w*SCALE,h*SCALE),resample)
    x,y=int(cx*SCALE-part.width/2),int(bottom*SCALE-part.height)
    shadow=Image.new("L",im.size)
    px,py=x+part.width*rx,y+part.height*ry
    sw,sh=rw*part.width*.44,part.height*.069
    ImageDraw.Draw(shadow).ellipse((px-sw,py-sh,px+sw,py+sh),fill=65)
    im.paste("#453a20",(0,0,*im.size),shadow.filter(ImageFilter.GaussianBlur(radius=part.height*.051)))
    im.paste(part,(x,y),part.getchannel("A"))

def icons():
    for key,*_ in GEAR:
        model=render(key)
        icon=Image.new("RGBA",(32,32))
        mini=ImageOps.contain(model,(30,30),resample)
        mini=ImageEnhance.Color(mini).enhance(1.22)
        mini=ImageEnhance.Contrast(mini).enhance(1.12)
        x,y=(32-mini.width)//2,(32-mini.height)//2
        icon.alpha_composite(mini,(x,y))
        mask=icon.getchannel("A")
        outline=Image.new("RGBA",icon.size,(20,25,23,255))
        outline.putalpha(mask.filter(ImageFilter.MaxFilter(3)).point(lambda a:a*.7))
        icon=Image.alpha_composite(outline,icon)
        icon.save(MOD/"42/media/textures"/("Item_FW_"+key+".png"))

def sheet():
    start(1500,1350)
    rect(0,0,1500,182,INK)
    rect(0,182,1500,193,"#d95226")
    rect(0,193,1500,199,GOLD)
    emblem(56,37,128)
    ink(210,51,"FIELDWORKS","ROCKEB",111,PAPER,width=876)
    rect(1114,37,1116,143,"#6a8a72")
    ink(1152,43,"KNOX COUNTY, KY","arialbd",21,GOLD,spacing=2)
    ink(1151,79,"FARM EQUIPMENT","ARIALNB",36,PAPER,width=298)
    ink(1153,122,"1993   /   CATALOG","consolab",19,PAPER,spacing=2)
    for x in [511,989]:
        rect(x,239,x+1,704,PALE)
        rect(x,771,x+1,1238,PALE)
    rect(53,737,1447,738,PALE)
    for i,tool in enumerate(GEAR):
        key,title,desc,mode,*_=tool
        cx,top=272+(i%3)*478,238+(i//3)*534
        ink(cx-207,top+5,"%02d"%(i+1),"consolab",24,RED)
        rect(cx-206,top+33,cx-181,top+36,RED)
        ink(cx-206,top+50,mode,"consolab",16,INK,spacing=1)
        # The hose reel is shown in three-quarter view, with room for the crank.
        place(tool,cx+10,top+353,391 if i==2 else 397,309 if i==2 else 348)
        ink(cx,top+384,title,"ROCKB",39,INK,"mt",419)
        ink(cx,top+438,desc,"arial",24,"#404b3f","mt",417)
    rect(0,1276,1500,1350,INK)
    ink(54,1304,"PROJECT ZOMBOID    /    BUILD 42","arialbd",19,PAPER,spacing=2)
    ink(1446,1304,"BLENDER MODEL PREVIEW    •    V0.4","consolab",20,GOLD,"rt",spacing=1)
    output=finish(DOCS/"Fieldworks-Equipment.png",1800)
    output.resize((1000,900),resample).save(ART/"cache/Proof.png")

def poster():
    start(800,800)
    rect(0,0,800,166,INK)
    emblem(40,45,102)
    ink(161,55,"FIELDWORKS","ROCKEB",77,PAPER,width=603)
    rect(0,166,800,177,"#d95226")
    rect(0,177,800,182,GOLD)
    ink(43,222,"FARM","ROCKEB",53,RED)
    ink(43,279,"EQUIPMENT","ROCKEB",51,INK,width=380)
    ink(47,347,"KNOX COUNTY  /  KY","consolab",24,INK,spacing=2)
    place(GEAR[0],466,729,635,522)
    rect(0,745,800,800,INK)
    ink(39,764,"PROJECT ZOMBOID","arialbd",22,PAPER,spacing=3)
    ink(760,764,"BUILD 42","arialbd",22,GOLD,"rt",spacing=3)
    out=finish(MOD/"42/poster.png",512)
    (MOD/"poster.png").write_bytes((MOD/"42/poster.png").read_bytes())

if __name__=="__main__":
    icons()
    sheet()
    poster()
