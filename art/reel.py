"""Compose the two synchronized camera passes into a silent 60 fps equipment reel."""
import json
import subprocess
from pathlib import Path
from PIL import Image
import catalogue as c

ROOT=Path(__file__).resolve().parents[1]
times=json.loads((ROOT/"art/timing.json").read_text())
notes=[
    ('Power','Tiller','ROTARY TINES'),
    ('Bagging','Mower','UNDER THE MOWER DECK'),
    ('Seedbed','Roller','WIRE DRUM'),
    ('Single-Row','Dibbler','DIBBLE WHEEL'),
    ('Wheel','Hoe','GUIDE WHEEL'),
]

def plate(i,n):
    top,bottom,label=notes[i]
    c.start(540,900)
    c.rect(0,0,540,147,c.INK)
    c.emblem(36,42,78)
    c.ink(129,55,'FIELDWORKS','ROCKEB',51,c.PAPER,width=373)
    c.rect(0,147,540,157,'#de5829')
    c.rect(0,157,540,163,c.GOLD)
    c.ink(43,213,f'0{i+1}   /   05','consolab',24,c.RED,spacing=2)
    c.ink(498,213,f'{n/60:.2f} s   CYCLE','consolab',22,c.INK,'rt',spacing=1)
    c.ink(40,267,top,'ROCKB',76,c.INK,width=451)
    c.ink(40,349,bottom,'ROCKB',76,c.INK,width=452)
    c.rect(40,457,500,823,c.INK)
    c.ink(61,792,label,'consolab',20,c.PAPER,spacing=2)
    for k in range(5):
        c.rect(420+14*k,796,428+14*k,805,c.GOLD if k==i else '#447266')
    c.ink(41,857,'BLENDER   /   ANIMATION PREVIEW','consolab',18,c.INK,spacing=1)
    return c.im.resize((540,900),Image.Resampling.LANCZOS)

mp4=ROOT/'docs/Fieldworks-Pushing.mp4'
cmd=['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s','1440x900',
     '-r','60','-i','-','-vcodec','libx264','-threads','8','-preset','fast','-crf','16',
     '-pix_fmt','yuv420p','-movflags','+faststart',str(mp4)]
with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
    for i,(key,(first,last)) in enumerate(times.items()):
        n=last+1-first
        stage=Image.new('RGB',(1440,900))
        stage.paste(plate(i,n))
        shots=[]
        for j in range(first,last+1):
            with Image.open(ROOT/f'art/cache/motion/{j:04d}.png') as image:
                assert image.size==(900,900)
                stage.paste(image,(540,0))
            with Image.open(ROOT/f'art/cache/detail/{j:04d}.png') as detail:
                assert detail.size==(912,640)
                stage.paste(detail.resize((456,320),Image.Resampling.LANCZOS),(42,459))
            shots.append(stage.tobytes())
        for rep in range(3):
            for shot in shots:
                proc.stdin.write(shot)
    proc.stdin.close()
    if proc.wait():
        raise SystemExit("Could not encode the preview")
print(mp4.name,mp4.stat().st_size,"bytes")
