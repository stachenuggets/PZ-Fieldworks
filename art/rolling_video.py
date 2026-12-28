"""Encode the two 60 Hz Blender passes and audition the packaged WAVs."""
import subprocess, tempfile, wave, json
from pathlib import Path

root=Path(__file__).resolve().parents[1]
frames=root/'art/cache/rolling'
audio=root/'Fieldworks/42/media/sound'
out=root/'docs/Fieldworks-Wheels.mp4'
timing=json.loads((root/'art/timing.json').read_text())
order=[]
pcm=bytearray()
for kind in ('PowerTiller','BagMower'):
    first,last=timing[kind]
    take=list(range(first,last+1))*4
    order+=take
    def read(cue):
        with wave.open(str(audio/f'FW_{kind}{cue}.wav'),'rb') as f:
            assert f.getframerate()==24000 and f.getnchannels()==1
            return f.readframes(f.getnframes())
    start,run,stop=map(read,['Start','Run','Stop'])
    size=800*len(take)-len(start)-len(stop)
    body=bytearray((run*10)[:size])
    # The loop itself is continuous. Taper the two transitions into one-shots.
    samples=memoryview(body).cast('h')
    for j in range(420):
        samples[j]=round(samples[j]*j/420)
        samples[-1-j]=round(samples[-1-j]*j/420)
    pcm.extend(start+body+stop)
with tempfile.TemporaryDirectory() as tmp:
    mix=Path(tmp)/'fieldworks.wav'
    with wave.open(str(mix),'wb') as wav:
        wav.setparams((1,2,24000,0,'NONE','not compressed'))
        wav.writeframes(pcm)
    cmd=['ffmpeg','-v','error','-y','-f','image2pipe','-framerate','60','-vcodec','png','-i','-',
         '-i',str(mix),'-pix_fmt','yuv420p','-c:v','libx264','-crf','16','-c:a','aac','-b:a','112k',
         '-movflags','+faststart',str(out)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as enc:
        for n in order: enc.stdin.write((frames/f'{n:04}.png').read_bytes())
        enc.stdin.close()
        if enc.wait(): raise RuntimeError('FFmpeg encoding failed')
    subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(out),'-f','null','-'],check=True)
    print(f'Validated {len(order)} rendered frames with six machine cues.')
