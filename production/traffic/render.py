"""Render a cinematic illustrative ring using the actual first paired trial."""
import json, math, subprocess, wave, hashlib, pathlib, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from model import *
W,H,FPS,DURATION=1080,1920,30,24
OUT=pathlib.Path(sys.argv[1] if len(sys.argv)>1 else "traffic-output")
OUT.mkdir(parents=True,exist_ok=True)
result=experiment()
a,b=case(result["rows"][0]["trial_seed"]),case(result["rows"][0]["trial_seed"],True)
fontpath="/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
boldpath="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
def font(n,bold=False):return ImageFont.truetype(boldpath if bold else fontpath,n)
def text(d,xy,s,n=45,c="#EAF4FF",bold=False):
    d.text(xy,s,font=font(n,bold),fill=c,anchor="mm",align="center",stroke_width=0)
def ring(im,hist,step,cx,cy,rx,ry,label,phase=0):
    d=ImageDraw.Draw(im)
    d.ellipse((cx-rx-45,cy-ry-36,cx+rx+45,cy+ry+45),fill="#071011",outline="#14252c",width=5)
    d.ellipse((cx-rx-30,cy-ry-25,cx+rx+30,cy+ry+25),fill="#26343b",outline="#4a6570",width=3)
    d.ellipse((cx-rx+28,cy-ry+24,cx+rx-28,cy+ry-24),fill="#060a0e",outline="#3a5960",width=4)
    for k in range(0,120,5):
        ang=k*math.tau/120+phase
        x=cx+rx*math.cos(ang);y=cy+ry*math.sin(ang)
        d.ellipse((x-2,y-2,x+2,y+2),fill="#73838a")
    ps,vs=hist[step]
    # Isometric-looking vehicle bodies in ring order, shaded roof and lamps.
    objs=[]
    for i,(p,v) in enumerate(zip(ps,vs)):
        theta=p*math.tau/CELLS+phase
        x=cx+rx*math.cos(theta);y=cy+ry*math.sin(theta)
        ang=math.degrees(math.atan2(ry*math.cos(theta),-rx*math.sin(theta)))
        car=Image.new("RGBA",(52,29)); cd=ImageDraw.Draw(car)
        cd.rounded_rectangle((2,4,50,27),5,fill="#000609")
        c="#FFB148" if v<=THRESHOLD else "#3AEBF0"
        cd.rounded_rectangle((3,1,50,24),5,fill=c,outline="#c2f3f4",width=1)
        cd.rounded_rectangle((14,4,34,21),4,fill="#18343d")
        cd.rectangle((6,5,9,9),fill="#FF5A48" if v<=THRESHOLD else "#724143")
        cd.rectangle((44,5,47,9),fill="#F2FFFF")
        cd.rectangle((44,16,47,20),fill="#F2FFFF")
        car=car.rotate(-ang,Image.Resampling.BICUBIC,expand=True)
        objs.append((y,x,car))
    for y,x,car in sorted(objs,key=lambda o:o[0]):im.paste(car,(int(x-car.width/2),int(y-car.height/2)),car)
    if label:text(ImageDraw.Draw(im),(cx,cy),label,35,"#B8D9E3",True)
def frame(t):
    im=Image.new("RGB",(W,H),"#020306");d=ImageDraw.Draw(im)
    # purposefully minimal explanatory text, actual first-trial replay 
    if t<2:
        text(d,(540,260),"WHY DOES TRAFFIC",65,bold=True);text(d,(540,340),"STOP FOR NO REASON?",65,bold=True)
        step=int(t*5);ring(im,a,step,540,1020,398,300,"",t*.15)
        text(d,(540,1440),"No crash. No lane closure.",43)
    elif t<6:
        text(d,(540,230),"Cars react to",58,bold=True);text(d,(540,300),"the car ahead.",58,bold=True)
        ring(im,b,min(20,8+int((t-2)*4)),540,940,400,300,"",.3)
        text(d,(540,1390),"A brief slowdown can spread.",42)
    elif t<9:
        text(d,(540,250),"We simulated",65,bold=True);text(d,(540,340),f"{TRIALS} paired runs",68,"#3AEBF0",True)
        ring(im,a,8,540,710,380,150,"Control")
        ring(im,b,8,540,1190,380,150,"One brief slowdown")
        text(d,(540,1480),"Same road. Same random drivers.",38)
    elif t<17:
        step=min(STEPS-1,int((t-9)/8*(STEPS-1)))
        text(d,(540,220),"FIRST PAIRED TRIAL",44,bold=True)
        ring(im,a,step,540,670,380,155,"Control")
        ring(im,b,step,540,1175,380,155,"One brief slowdown")
        text(d,(540,920),f"Simulated time: {step+1}s",38)
        text(d,(540,1450),"Amber = slow car",38,"#FFB148")
    else:
        text(d,(540,220),"WHAT HAPPENED?",58,bold=True)
        text(d,(540,370),"Mean slow-vehicle seconds",41)
        text(d,(540,560),"Control",40)
        text(d,(540,655),f'{result["control_mean"]:,.0f}',85,"#3AEBF0",True)
        text(d,(540,845),"Brief slowdown",40)
        text(d,(540,940),f'{result["slowdown_mean"]:,.0f}',85,"#FFB148",True)
        text(d,(540,1150),f'{result["mean_difference"]:+,.1f} seconds',60,bold=True)
        text(d,(540,1270),f'{result["increased_trials"]} of {TRIALS} runs increased',40)
        text(d,(540,1435),"Simplified ring-road model",38,"#B8D9E3")
    return im
# Original non-musical engine-like noise. Wave envelope follows actual slow fraction.
rate=44100
rng=np.random.default_rng(SEED)
samples=rng.normal(0,1,rate*DURATION)
# moving-average lowpass produces soft tire/engine noise; no melody.
samples=np.convolve(samples,np.ones(32)/32,mode="same")
for i in range(DURATION*10):
    t=i/10;step=min(STEPS-1,max(0,int((t-9)/8*(STEPS-1))))
    slow=sum(v<=THRESHOLD for v in b[step][1])/CARS
    samples[i*rate//10:(i+1)*rate//10]*=.12+.20*slow
samples*=np.minimum(1,np.arange(len(samples))/rate)*np.minimum(1,np.arange(len(samples))[::-1]/rate)
with wave.open(str(OUT/"sound.wav"),"wb") as f:
    f.setparams((1,2,rate,0,"NONE","not compressed"));f.writeframes((np.clip(samples,-1,1)*32767).astype("<i2").tobytes())
mp4=OUT/"traffic.mp4"
cmd=["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-i",str(OUT/"sound.wav"),"-c:v","libx264","-preset","veryfast","-crf","20","-pix_fmt","yuv420p","-c:a","aac","-b:a","128k","-af","loudnorm=I=-17:TP=-2:LRA=7","-movflags","+faststart","-shortest",str(mp4)]
p=subprocess.Popen(cmd,stdin=subprocess.PIPE)
for i in range(DURATION*FPS):p.stdin.write(frame(i/FPS).tobytes())
p.stdin.close()
if p.wait():raise RuntimeError("ffmpeg failed")
result["asset_sha256"]=hashlib.sha256(mp4.read_bytes()).hexdigest()
result["caption"]=f"We ran {TRIALS} paired randomized experiments on a simplified circular road. Mean difference: {result['mean_difference']:+.1f} slow-vehicle seconds, not a real-road prediction."
(OUT/"manifest.json").write_text(json.dumps(result,indent=2))
print(result["asset_sha256"],result["mean_difference"])
