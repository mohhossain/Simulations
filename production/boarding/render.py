"""Original top-down dimensional cabin rendering, matched actual first-trial replay."""
from pathlib import Path
import sys,json,hashlib,subprocess,math,functools,wave
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from model import *
W,H,FPS,DURATION=1080,1920,30,24
OUT=Path(sys.argv[1] if len(sys.argv)>1 else "boarding-output").resolve()
OUT.mkdir(parents=True,exist_ok=True)
R=experiment()
stow,penalty,a,b=attributes(R["results"][0]["trial_seed"])
ta,ha=run(a,stow,penalty,True)
tb,hb=run(b,stow,penalty,True)
CENTER=493
BG="#03070A";WHITE="#EAF7F9";MUTED="#9AB6C4";CYAN="#5CEBEE";AMBER="#FFC16B";TEAL="#183C4A"
FONTPATH="/usr/share/fonts/truetype/dejavu/DejaVuSans"
@functools.lru_cache(maxsize=32)
def font(size,bold=False):
    return ImageFont.truetype(FONTPATH+("-Bold" if bold else "")+".ttf",size)
def txt(d,y,s,size=45,color=WHITE,bold=False,x=CENTER):
    d.text((x,y),s,font=font(size,bold),fill=color,anchor="mm")
def lines(d,y,arr,size=58,step=65,c=WHITE):
    for j,s in enumerate(arr):txt(d,y+j*step,s,size,c,True)
# Cabin design in local physical cell coordinates. All positions map to model row exactly.
CW,CH=520,1224
ROW_Y=136
PITCH=85
SEAT_X=(118,195,325,402)
AISLE=260
def yrow(r):return ROW_Y+r*PITCH
def rr(d,box,rad,**kwargs):d.rounded_rectangle(tuple(int(v) for v in box),int(rad),**kwargs)
def seat_base(d,x,y,right):
    rr(d,(x-32,y-35,x+32,y+38),11,fill="#050B0F")
    rr(d,(x-28,y-33,x+28,y+33),8,fill="#244450",outline="#526C77",width=2)
    rr(d,(x-24,y-30,x+24,y-13),5,fill="#50707B")
    rr(d,(x-21,y-9,x+21,y+28),9,fill="#193442",outline="#294954",width=2)
    rr(d,(x-32,y-9,x-26,y+30),2,fill="#81919A")
    rr(d,(x+26,y-9,x+32,y+30),2,fill="#637B84")
def base_cabin():
    im=Image.new("RGBA",(CW,CH))
    d=ImageDraw.Draw(im)
    # Deep fuselage sidewalls, floor and window highlights.
    rr(d,(21,8,499,CH-8),98,fill="#020609")
    rr(d,(27,9,493,CH-15),92,fill="#203744",outline="#638395",width=3)
    rr(d,(44,33,476,CH-36), 70,fill="#0E202A")
    rr(d,(57,52,463,CH-53),61,fill="#10242D",outline="#294653",width=2)
    rr(d,(225,72,295,CH-72),15,fill="#182D35",outline="#3F555D",width=2)
    d.line((230,81,230,CH-80),fill="#3C5B66",width=1)
    d.line((290,81,290,CH-80),fill="#3C5B66",width=1)
    # Windows and visible row boundaries.
    for r in range(ROWS):
        y=yrow(r)
        for x in (58,462):
            rr(d,(x-8,y-25,x+8,y+25),8,fill="#587680",outline="#9AB1B4",width=2)
            rr(d,(x-5,y-20,x+5,y+20),5,fill="#294D58")
        for x in SEAT_X:seat_base(d,x,y,x>AISLE)
        d.line((232,y+42,288,y+42),fill="#29434D",width=2)
        d.text((71,y),str(r+1),font=font(12,True),fill="#8FAAB6",anchor="mm")
    d.text((260,42),"ENTRY",font=font(16,True),fill=MUTED,anchor="mm")
    d.polygon(((253,57),(267,57),(260,68)),fill=CYAN)
    return im
BASE=base_cabin()
skin=[("#CF9F79","#EFC7A0"),("#AE7B5E","#D69B73"),("#D6A688","#F3CEB0"),("#876248","#BA8962")]
def human(d,x,y,pid,moving,remaining=0,seated=False):
    # top-down head, torso, arms, shoes and actual carried bag; fits row-cell.
    k=pid%len(skin);side,light=skin[k]
    jacket="#667E8A" if seated else AMBER if remaining else CYAN
    shadow="#030609"
    if seated:
        rr(d,(x-19,y-12,x+19,y+24),10,fill=shadow)
        rr(d,(x-17,y-10,x+17,y+21),9,fill="#284B58",outline="#7897A1",width=1)
        d.ellipse((x-10,y-19,x+10,y+1),fill=side,outline="#382F28",width=1)
        d.ellipse((x-8,y-18,x+7,y-3),fill=light)
        return
    rr(d,(x-18,y-26,x+18,y+29),12,fill=shadow)
    rr(d,(x-6,y+10,x-1,y+27),3,fill="#8796A0")
    rr(d,(x+3,y+10,x+8,y+27),3,fill="#8796A0")
    rr(d,(x-17,y-9,x+17,y+17),9,fill=jacket,outline="#C1E4E6" if not remaining else "#E8D1A2",width=1)
    d.line((x-11,y,x+10,y),fill="#1C454D" if not remaining else "#835C24",width=2)
    d.ellipse((x-10,y-18,x+10,y+2),fill=side,outline="#352F2B",width=1)
    d.ellipse((x-8,y-17,x+6,y-2),fill=light)
    # bag hangs beside passenger; stays inside their aisle cell
    bx=x+19
    rr(d,(bx-6,y+5,bx+7,y+24),3,fill="#303B43",outline="#95A3AD",width=1)
    d.line((bx-3,y+4,bx+3,y+4),fill="#D5E1E5",width=2)
    if remaining:
        rr(d,(x-26,y-29,x+26,y+31),12,outline=AMBER,width=2)
        d.ellipse((x+16,y-25,x+24,y-17),fill=AMBER)
def cabin(trace,step):
    snap=trace[min(max(0,step),len(trace)-1)]
    im=BASE.copy()
    d=ImageDraw.Draw(im)
    for pid in snap["seated"]:human(d,SEAT_X[seat(pid)],yrow(row(pid)),pid,False,seated=True)
    for r,pid in enumerate(snap["aisle"]):
        if pid is not None:human(d,AISLE,yrow(r),pid,not snap["remaining"][r],snap["remaining"][r])
    return im,snap
def place(im,src,x,y,width,crop=None):
    if crop is not None:src=src.crop(crop)
    dsth=round(src.height*width/src.width)
    src=src.resize((width,dsth), Image.Resampling.LANCZOS)
    im.paste(src,(int(x),int(y)),src)
    return dsth
# Background contact shadows / cool lighting, nondecorative and no branding.
BGI=Image.new("RGB",(W,H),BG)
bd=ImageDraw.Draw(BGI)
bd.ellipse((-170,210,1120,1720),fill="#071017")
bd.ellipse((-80,300,1030,1660),fill="#08151B")
bd.ellipse((50,440,930,1540),fill="#091820")
def frame(t):
    im=BGI.copy();d=ImageDraw.Draw(im)
    if t<2.7:
        lines(d,238,["IS BACK-TO-FRONT","ACTUALLY FASTER?"],61,76)
        step=int(t/2.7*6)
        ca,s=cabin(ha,step)
        # Crop actual first four rows; camera creeps toward the aisle.
        crop=(48,69,472,465)
        width=815+int(t*12)
        place(im,ca,CENTER-width/2,510,width,crop)
        txt(d,1380,"48 passengers. One narrow aisle.",36,MUTED)
        txt(d,1450,"Illustrative single-aisle cabin",29,MUTED)
    elif t<6.3:
        lines(d,238,["A BAG CAN","BLOCK THE AISLE"],62,76)
        step=4+int((t-2.7)/3.6*6)
        ca,s=cabin(ha,step)
        crop=(50,55,470,475)
        place(im,ca,84,488,818,crop)
        txt(d,1370,"Amber: luggage / seat interference",35,AMBER,True)
        txt(d,1444,"Cyan: moving in the aisle",32,CYAN)
    elif t<9.5:
        lines(d,232,["100 PAIRED","SIMULATIONS"],62,74)
        txt(d,419,"Same 48 assigned seats and luggage",34,MUTED)
        for x,trace,label in ((76,ha,"Random"),(518,hb,"Back-first blocks")):
            ca,_=cabin(trace,0)
            txt(d,492,label,31,WHITE,True,x=x+195)
            place(im,ca,x,536,390)
        txt(d,1492,"Only the boarding order changes.",35,WHITE)
    elif t<17.8:
        sim=int((t-9.5)/8.3*(max(ta,tb)+1))
        txt(d,210,"FIRST PAIRED TRIAL",50,WHITE,True)
        txt(d,280,f"Model clock: {sim:03d}s",36,MUTED)
        txt(d,350,"Replay accelerated ~29×",29,MUTED)
        for x,trace,label,total in ((76,ha,"Random",ta),(518,hb,"Back-first blocks",tb)):
            ca,s=cabin(trace,sim)
            txt(d,425,label,31,WHITE,True,x=x+195)
            place(im,ca,x,470,390)
            num=len(s["seated"])
            txt(d,1422,f"{num} / {N} seated",35,CYAN if num==N else WHITE,True,x=x+195)
            if num==N:txt(d,1474,f"Done: {total}s",29,CYAN,x=x+195)
        txt(d,1534,"Amber = blocking the aisle",30,AMBER)
    else:
        lines(d,230,["RANDOM WAS","FASTER HERE"],62,75)
        txt(d,409,"Mean modeled boarding time",37,MUTED)
        # Actual numerical results, exact values rounded to tenths on-screen.
        txt(d,552,"Random order",40,WHITE)
        txt(d,643,f"{R['random_mean']:.2f} s",86,CYAN,True)
        txt(d,800,"Back-to-front blocks",40,WHITE)
        txt(d,890,f"{R['back_mean']:.2f} s",86,AMBER,True)
        d.line((200,1010,786,1010),fill="#345564",width=2)
        txt(d,1095,f"{R['mean_back_minus_random']:+.2f} seconds",60,WHITE,True)
        txt(d,1185,"with back-to-front boarding",35,MUTED)
        txt(d,1310,f"Random faster in {R['random_faster']} of {TRIALS} trials",38,CYAN,True)
        txt(d,1450,"Simplified model — not a flight prediction",29,MUTED)
    return im
# Original synthetic narration with locally available generic voice, no likeness imitation.
SCRIPT=[
 (0,2.67,"Does boarding from the back save time?"),
 (2.7,3.55,"One bag blocks the aisle."),
 (6.3,3.12,"We ran one hundred matched trials."),
 (9.5,8.24,"Same people and bags. We changed only their order. Amber means the aisle is blocked."),
 (17.8,6.14,"Random was twenty seconds faster on average. This is a model.")]
RATE=44100
def readwav(p):
    with wave.open(str(p),"rb") as f:
        assert f.getframerate()==RATE and f.getnchannels()==1 and f.getsampwidth()==2
        return np.frombuffer(f.readframes(f.getnframes()),dtype="<i2").astype(float)/32768
def wav(p,arr):
    with wave.open(str(p),"wb") as f:
        f.setparams((1,2,RATE,0,"NONE","not compressed"))
        f.writeframes((np.clip(arr,-1,1)*32767).astype("<i2").tobytes())
def synth():
    voice=np.zeros(RATE*DURATION)
    for i,(start,window,line) in enumerate(SCRIPT):
        script=OUT/f"speech-{i}.txt";script.write_text(line)
        raw=OUT/f"voice-{i}.wav"
        subprocess.run(["ffmpeg","-y","-v","error","-f","lavfi","-i",f"flite=textfile={script}:voice=rms","-ar",str(RATE),"-ac","1",str(raw)],check=True)
        data=readwav(raw)
        if len(data)/RATE>window-.04:
            speed=(len(data)/RATE)/(window-.04)
            adj=OUT/f"voice-{i}-fit.wav"
            subprocess.run(["ffmpeg","-y","-v","error","-i",str(raw),"-af",f"atempo={min(1.95,speed):.6f}","-ar",str(RATE),"-ac","1",str(adj)],check=True)
            data=readwav(adj)
        if len(data)>int(window*RATE):raise RuntimeError("Speech exceeds scene")
        data*=.105/max(np.sqrt(np.mean(data**2)),1e-7)
        index=int(start*RATE)
        voice[index:index+len(data)]+=np.clip(data,-.68,.68)
    # Soft original ventilation hiss, deterministic seed. No music or protected recording.
    rng=np.random.default_rng(SEED)
    noise=np.convolve(rng.normal(size=len(voice)),np.ones(36)/36,mode="same")
    noise*=.008/max(np.sqrt(np.mean(noise**2)),1e-8)
    fade=np.minimum(1,np.arange(len(voice))/(RATE*.16))*np.minimum(1,np.arange(len(voice))[::-1]/(RATE*.25))
    bed=noise*fade
    wav(OUT/"narration.wav",voice);wav(OUT/"ambient.wav",bed)
    wav(OUT/"sound.wav",voice+bed)
synth()
mp4=OUT/"boarding.mp4"
cmd=["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-i",str(OUT/"sound.wav"),"-c:v","libx264","-preset","veryfast","-crf","20","-pix_fmt","yuv420p","-c:a","aac","-b:a","128k","-af","loudnorm=I=-17.5:TP=-2.5:LRA=7","-ar","48000","-movflags","+faststart","-shortest",str(mp4)]
p=subprocess.Popen(cmd,stdin=subprocess.PIPE)
for i in range(DURATION*FPS):
    im=frame(i/FPS)
    if i in (30,120,220,400,650):im.save(OUT/f"frame-{i}.png")
    p.stdin.write(im.tobytes())
p.stdin.close()
if p.wait():raise RuntimeError("Encode failed")
R["asset_sha256"]=hashlib.sha256(mp4.read_bytes()).hexdigest()
R["renderer_version"]="boarding-overhead-v1";R["speech_script"]=[line for _,_,line in SCRIPT]
R["caption"]="We ran 100 paired randomized simulations of a 48-seat single-aisle cabin. Random boarding averaged 222.16 modeled seconds; back-to-front blocks averaged 242.41 (20.25 longer). These are model results, not real flight times."
(OUT/"manifest.json").write_text(json.dumps(R,indent=2))
print(R["asset_sha256"],R["random_mean"],R["back_mean"],R["mean_back_minus_random"])
