"""Traffic v2: collision-safe cell-scale subjects, camera framing and timed narration.
Model, first trial, random seed and measured outcome are unchanged.
All graphics, tire sound and synthetic narration are original procedural assets.
"""
import json, math, subprocess, wave, hashlib, pathlib, sys, functools
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from model import *
W,H,FPS,DURATION=1080,1920,30,24
OUT=pathlib.Path(sys.argv[1] if len(sys.argv)>1 else "traffic-output").resolve()
OUT.mkdir(parents=True,exist_ok=True)
result=experiment()
seed=result["rows"][0]["trial_seed"]
a,b=case(seed),case(seed,True)
CX=486
BG="#020609"; CYAN="#48E6F0"; AMBER="#FFB148"; WHITE="#EDF8FA"; MUTED="#97B2BD"
@functools.lru_cache(maxsize=80)
def font(n,bold=False):
    return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans"+("-Bold" if bold else "")+".ttf",n)
def txt(d,y,s,n=44,c=WHITE,bold=False,x=CX):
    d.text((x,y),s,font=font(n,bold),fill=c,anchor="mm",align="center")
def lines(d,y,strings,n=54,c=WHITE,bold=True,step=66):
    for j,s in enumerate(strings):txt(d,y+j*step,s,n,c,bold)
def state(hist,st):
    st=max(0.,min(STEPS-1.,st)); i=int(st); f=st-i
    ps,vs=hist[i]
    nxt=hist[min(i+1,STEPS-1)][0]
    return [(p+((q-p)%CELLS)*f)%CELLS for p,q in zip(ps,nxt)],vs
def body(d,x,y,length,width,slow,focus=False):
    # Length strictly below one cell's visual pitch. Shadow is part of sprite.
    c=AMBER if slow else CYAN
    d.rounded_rectangle((x-length/2,y-width/2+2,x+length/2,y+width/2+5),max(2,int(width*.25)),fill="#000207")
    d.rounded_rectangle((x-length/2,y-width/2,x+length/2,y+width/2),max(2,int(width*.25)),fill=c,outline="#B6E8E5",width=1)
    d.rounded_rectangle((x-length*.18,y-width*.34,x+length*.25,y+width*.34),2,fill="#18343D")
    d.line((x-length*.37,y-width*.24,x-length*.37,y+width*.24),fill="#FF5442" if slow else "#77423C",width=max(1,int(width*.14)))
    d.line((x+length*.38,y-width*.23,x+length*.38,y+width*.23),fill=WHITE,width=max(1,int(width*.12)))
    if focus: d.rounded_rectangle((x-length/2-4,y-width/2-4,x+length/2+4,y+width/2+4),5,outline=WHITE,width=2)
@functools.lru_cache(maxsize=256)
def sprite(slow,angle):
    # 13x6 car fits minimum 17.8 px cell spacing; even diagonal footprint < pitch.
    im=Image.new("RGBA",(20,14));body(ImageDraw.Draw(im),10,6,13,6,slow)
    return im.rotate(-angle,Image.Resampling.BICUBIC,expand=True)
def ring(im,hist,st,cy,r=330,label="",phase=0):
    d=ImageDraw.Draw(im)
    # Near top-down view prevents false overlap caused by perspective compression.
    d.ellipse((CX-r-28,cy-r-28,CX+r+28,cy+r+28),fill="#090F15",outline="#22404A",width=3)
    d.ellipse((CX-r-16,cy-r-16,CX+r+16,cy+r+16),fill="#28383F",outline="#53707A",width=2)
    d.ellipse((CX-r+16,cy-r+16,CX+r-16,cy+r-16),fill="#061014",outline="#41565C",width=2)
    for k in range(CELLS):
        th=k*math.tau/CELLS+phase
        x=CX+r*math.cos(th);y=cy+r*math.sin(th)
        d.ellipse((x-1,y-1,x+1,y+1),fill="#73838A")
    ps,vs=state(hist,st)
    # All visible bodies within each arc cell. No fake lane, overlap or extra vehicle.
    for i,(p,v) in enumerate(zip(ps,vs)):
        th=p*math.tau/CELLS+phase
        x=CX+r*math.cos(th);y=cy+r*math.sin(th)
        ang=int(round(math.degrees(th+math.pi/2)/5))*5
        car=sprite(v<=THRESHOLD,ang)
        im.paste(car,(int(x-car.width/2),int(y-car.height/2)),car)
    if label:txt(d,cy-21,label,33,MUTED,True)
    txt(d,cy+31,f"{sum(v<=THRESHOLD for v in vs)} slow",38,AMBER,True)
def strip(im,hist,st,cy=920,scale=49):
    d=ImageDraw.Draw(im);ps,vs=state(hist,st)
    # Local unwrapped arc around car 0; cell positions follow the simulated model.
    camera=ps[0];mid=CX+110
    d.rounded_rectangle((72,cy-118,906,cy+118),30,fill="#0B151C",outline="#32616E",width=3)
    d.rounded_rectangle((72,cy-63,906,cy+63),7,fill="#27383F",outline="#4B626C",width=2)
    for k in range(-11,12):
        x=mid+(k-(camera%1))*scale
        if 74<x<903:
            d.line((x,cy-54,x,cy+54),fill="#374B50",width=2)
            d.line((x-8,cy+46,x+8,cy+46),fill="#A3B5B6",width=2)
    for i,(p,v) in enumerate(zip(ps,vs)):
        delta=(p-camera+CELLS/2)%CELLS-CELLS/2
        x=mid+delta*scale
        # Never truncate a vehicle body at road edge; this is a moving local window.
        if 108<=x<=870:
            body(d,x,cy,scale*.70,42,v<=THRESHOLD,focus=i==0)
    # Direction indicator only; no invented values.
    d.line((710,cy-88,844,cy-88),fill=MUTED,width=3);d.polygon(((844,cy-88),(830,cy-97),(830,cy-79)),fill=MUTED)
def frame(t):
    im=Image.new("RGB",(W,H),BG);d=ImageDraw.Draw(im)
    # Arc-light framing creates depth without misrepresenting the geometry.
    d.ellipse((70,340,900,1420),outline="#10242C",width=2)
    if t<2.7:
        lines(d,236,["WHY DOES TRAFFIC","STOP ON ITS OWN?"],55)
        strip(im,b,8+t*1.9,920,76)
        txt(d,1390,"No crash. No road closure.",38,MUTED)
    elif t<6.2:
        lines(d,235,["ONE DRIVER","BRIEFLY STOPS"],58)
        strip(im,b,10+(t-2.7)*3,910,76)
        txt(d,1150,"Drivers react to the car ahead.",37,WHITE)
        txt(d,1250,"Amber = moving slowly",34,AMBER)
    elif t<9.2:
        lines(d,236,["WE RAN 100","PAIRED SIMULATIONS"],55,CYAN)
        ring(im,a,8,815,338,"Same road")
        txt(d,1345,"Matched random driver behavior",36,WHITE)
        txt(d,1410,"Only one brief stop changes.",35,MUTED)
    elif t<17.8:
        st=(t-9.2)/8.6*(STEPS-1)
        txt(d,186,"ACTUAL FIRST PAIRED TRIAL",36,WHITE,True)
        ring(im,a,st,520,280,"Control")
        ring(im,b,st,1180,280,"Brief stop")
        # Pair view: 280px radius gives >14.6px arc spacing; compact bodies fit.
        txt(d,850,f"Simulated time: {int(st)+1}s",32,MUTED)
        txt(d,1525,"Amber = slow",34,AMBER)
    else:
        lines(d,218,["MORE TIME","MOVING SLOWLY"],57)
        # The primary metric sums slow vehicle-seconds across all vehicles.
        txt(d,412,"Mean time spent moving slowly",38,MUTED)
        txt(d,470,"(vehicle-seconds, 100 trials)",32,MUTED)
        txt(d,624,"Control",37);txt(d,704,f"{result['control_mean']:,.0f}",85,CYAN,True)
        txt(d,850,"Brief stop",37);txt(d,930,f"{result['slowdown_mean']:,.0f}",85,AMBER,True)
        txt(d,1120,f"{result['mean_difference']:+.1f}",78,WHITE,True)
        txt(d,1210,"slow vehicle-seconds on average",38)
        txt(d,1340,f"{result['increased_trials']} of {TRIALS} trials increased",37,AMBER,True)
        txt(d,1450,"Idealized ring-road model",32,MUTED)
    return im
# Minimum physical sprite diagonal fits the smallest ring cell (r=280).
rate=44100
SPEECH=[(0,2.65,"Why does traffic stop on its own?"),
        (2.7,3.45,"One driver stops. Each driver reacts to the car ahead."),
        (6.2,3.0,"We ran one hundred paired simulations."),
        (9.25,8.4,"Same road, same random behavior. We changed only one brief stop. Watch how slow cars spread."),
        (17.8,5.95,"The brief stop added eighty nine slow vehicle seconds, on average. Only in this model.")]
def readwav(path):
    with wave.open(str(path),"rb") as f:
        assert f.getframerate()==rate and f.getnchannels()==1 and f.getsampwidth()==2
        return np.frombuffer(f.readframes(f.getnframes()),dtype="<i2").astype(float)/32768
def synth():
    voice=np.zeros(rate*DURATION)
    for i,(start,window,s) in enumerate(SPEECH):
        script=OUT/f"voice-{i}.txt";script.write_text(s)
        raw=OUT/f"voice-{i}.wav"
        subprocess.run(["ffmpeg","-y","-v","error","-f","lavfi","-i",f"flite=textfile={script}:voice=slt","-ar",str(rate),"-ac","1",str(raw)],check=True)
        data=readwav(raw);duration=len(data)/rate
        if duration>window-.08:
            speed=duration/(window-.08);adj=OUT/f"voice-{i}-fit.wav"
            subprocess.run(["ffmpeg","-y","-v","error","-i",str(raw),"-af",f"atempo={min(1.95,speed):.6f}","-ar",str(rate),"-ac","1",str(adj)],check=True)
            data=readwav(adj)
        if len(data)>int(window*rate):raise RuntimeError("Narration does not fit scripted scene")
        rms=np.sqrt(np.mean(data**2));data*=.11/max(rms,1e-7)
        data=np.clip(data,-.7,.7);idx=int(start*rate);voice[idx:idx+len(data)]+=data
    rng=np.random.default_rng(SEED)
    noise=np.convolve(rng.normal(size=len(voice)),np.ones(48)/48,mode="same")
    noise*=.013/max(np.sqrt(np.mean(noise**2)),1e-8)
    for i in range(DURATION*10):
        t=i/10;step=min(STEPS-1,max(0,int((t-9.2)/8.6*(STEPS-1))))
        noise[i*rate//10:(i+1)*rate//10]*=.6+.4*sum(v<=THRESHOLD for v in b[step][1])/CARS
    fade=np.minimum(1,np.arange(len(voice))/(rate*.15))*np.minimum(1,np.arange(len(voice))[::-1]/(rate*.3))
    with wave.open(str(OUT/"sound.wav"),"wb") as f:
        f.setparams((1,2,rate,0,"NONE","not compressed"));f.writeframes((np.clip(voice+noise*fade,-1,1)*32767).astype("<i2").tobytes())
synth()
mp4=OUT/"traffic.mp4"
cmd=["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-i",str(OUT/"sound.wav"),"-c:v","libx264","-preset","veryfast","-crf","20","-pix_fmt","yuv420p","-c:a","aac","-b:a","128k","-af","loudnorm=I=-17.5:TP=-2.5:LRA=7","-ar","48000","-movflags","+faststart","-shortest",str(mp4)]
p=subprocess.Popen(cmd,stdin=subprocess.PIPE)
for i in range(DURATION*FPS):p.stdin.write(frame(i/FPS).tobytes())
p.stdin.close()
if p.wait():raise RuntimeError("ffmpeg failed")
result["asset_sha256"]=hashlib.sha256(mp4.read_bytes()).hexdigest()
result["renderer_version"]="traffic-v2";result["speech_script"]=[s for _,_,s in SPEECH]
result["caption"]=f"We ran {TRIALS} paired randomized experiments on a simplified circular road. Mean difference: {result['mean_difference']:+.1f} slow-vehicle seconds, not a real-road prediction."
(OUT/"manifest.json").write_text(json.dumps(result,indent=2))
print(result["asset_sha256"],result["mean_difference"])
