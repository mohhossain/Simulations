"""Original procedural firefly-inspired visualization of actual paired oscillator states."""
from pathlib import Path
import sys,json,hashlib,subprocess,math,random,functools,wave
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
from model import *
W,H,FPS,DURATION=1080,1920,30,24
OUT=Path(sys.argv[1] if len(sys.argv)>1 else "firefly-output").resolve();OUT.mkdir(parents=True,exist_ok=True)
R=experiment();p,w=inputs(R["results"][0]["trial_seed"]);a,ar=simulate(p,w,0);b,br=simulate(p,w,COUPLED_K)
CENTER=493;WHITE="#ECF8F2";MUTED="#A0B7AC";CYAN="#51E6DD";AMBER="#FFD47B";BG="#030908"
FP="/usr/share/fonts/truetype/dejavu/DejaVuSans"
@functools.lru_cache(maxsize=30)
def font(n,bold=False):return ImageFont.truetype(FP+("-Bold" if bold else "")+".ttf",n)
def txt(d,y,s,n=42,c=WHITE,bold=False,x=CENTER):d.text((x,y),s,font=font(n,bold),fill=c,anchor="mm")
def lines(d,y,strings,n=61,step=72,c=WHITE):
    for i,s in enumerate(strings):txt(d,y+i*step,s,n,c,True)
rng=random.Random(SEED^0xF1F1)
# Layout independent of model phases. Fixed relative grid-jitter positions used identically for both arms.
POS=[]
for i in range(N):
    r,c=divmod(i,8);POS.append(((c+.5+rng.uniform(-.29,.29))/8,(r+.5+rng.uniform(-.29,.29))/6,rng.randrange(-45,46,15)))
def glow(theta):return ((1+math.cos(float(theta)))/2)**5
def layer(im,draw_fn):
    l=Image.new("RGBA",im.size);draw_fn(ImageDraw.Draw(l));return Image.alpha_composite(im,l)
# Individual drawn insect (dark shell, overlapping wing sheaths, segmented luminous abdomen, antennae, legs).
# Glow is a soft localized ellipse, not full-frame strobe. Cache finite brightness bins and rotations.
@functools.lru_cache(maxsize=450)
def insect(brightness,angle):
    q=brightness/24
    im=Image.new("RGBA",(240,240))
    # Soft halo expanded with actual phase; rendered in concentric low-opacity layers.
    radii=(12,22,34,47,60)
    if q>0.001:
        for j,r in reversed(list(enumerate(radii))):
            alpha=int((.06+.2*(1-j/len(radii)))*q*255)
            im=layer(im,lambda d,r=r,alpha=alpha:d.ellipse((120-r,148-r,120+r,148+r),fill=(221,203,90,alpha)))
    im=im.filter(ImageFilter.GaussianBlur(5))
    d=ImageDraw.Draw(im)
    # Silhouette contact shading, thin legs and antennae.
    for y,dy in ((94,-16),(115,0),(135,18)):
        d.line((112,y,79,y+dy,68,y+dy+4),fill="#52756A",width=4)
        d.line((128,y,161,y+dy,172,y+dy+4),fill="#52756A",width=4)
    d.line((115,76,103,54,90,43),fill="#709184",width=3)
    d.line((125,76,137,54,150,43),fill="#709184",width=3)
    d.ellipse((97,60,143,99),fill="#192D29",outline="#729A84",width=3)
    d.ellipse((101,67,109,75),fill="#95B4A1")
    d.ellipse((131,67,139,75),fill="#95B4A1")
    d.rounded_rectangle((95,88,145,117),11,fill="#344E3E",outline="#66836C",width=2)
    d.rounded_rectangle((93,108,147,177),21,fill="#253B2E",outline="#54705D",width=3)
    # Elytra split; luminous tail is exposed at abdomen tip.
    d.rounded_rectangle((95,102,119,149),10,fill="#294D3F",outline="#75917A",width=2)
    d.rounded_rectangle((121,102,145,149),10,fill="#213F35",outline="#648271",width=2)
    d.line((114,109,114,140),fill="#74997E",width=2);d.line((127,109,127,140),fill="#74997E",width=2)
    tail=(int(63+192*q),int(71+166*q),int(48+105*q))
    d.rounded_rectangle((101,147,139,177),11,fill=tail,outline="#A4A16D",width=2)
    d.line((104,158,136,158),fill=(int(45+130*q),int(49+110*q),int(26+55*q)),width=2)
    d.line((107,168,133,168),fill=(int(45+130*q),int(49+110*q),int(26+55*q)),width=2)
    return im.rotate(angle,resample=Image.Resampling.BICUBIC,center=(120,120),expand=False)
@functools.lru_cache(maxsize=1800)
def insect_size(q,angle,size):return insect(q,angle).resize((size,size),Image.Resampling.LANCZOS)
def bugs(im,phase,rect,size=74,indices=None):
    if indices is None:indices=range(N)
    x,y,w,h=rect
    for j in indices:
        px,py,angle=POS[j]
        q=round(24*glow(phase[j]));ds=insect_size(q,angle,size)
        im.paste(ds,(round(x+w*px-size/2),round(y+h*py-size/2)),ds)
def centered_bug(im,theta,x,y,size,angle):
    src=insect_size(round(24*glow(theta)),angle,size)
    im.paste(src,(int(x-size/2),int(y-size/2)),src)
def terrain():
    # Smooth low-key radial moonlit atmosphere; original soft-focus leaf silhouettes.
    yy,xx=np.mgrid[0:H,0:W];r2=((xx-490)/590)**2+((yy-940)/870)**2
    f=np.exp(-1.65*r2);g=np.exp(-2.2*((xx-780)/560)**2-2.4*((yy-180)/550)**2)
    arr=np.zeros((H,W,3),dtype=np.uint8)
    arr[:,:,0]=(2+7*f+4*g).astype(np.uint8);arr[:,:,1]=(6+25*f+13*g).astype(np.uint8);arr[:,:,2]=(5+15*f+10*g).astype(np.uint8)
    im=Image.fromarray(arr,"RGB")
    leaves=Image.new("RGBA",(W,H));d=ImageDraw.Draw(leaves);v=random.Random(SEED^0xA9CE)
    for x in (12,1050):
        for i in range(10):
            y=v.randint(400,1700);side=1 if x<500 else -1
            dx=side*v.randint(40,120);dy=v.randint(-75,75)
            x2=x+dx;y2=y+dy
            d.line((x,y+110,x2,y2),fill=(35,72,51,110),width=6)
            d.polygon([(x2-32,y2),(x2-8,y2-31),(x2+34,y2-12),(x2+40,y2+12),(x2+15,y2+28)],fill=(30,66,45,135))
    im.paste(leaves,(0,0),leaves.filter(ImageFilter.GaussianBlur(10)))
    return im
BGI=terrain()
def panel(im,phase,x,y,w,h):
    d=ImageDraw.Draw(im)
    d.rounded_rectangle((x,y,x+w,y+h),31,fill="#071611",outline="#24483A",width=3)
    # Soft diagonal leaf shadows, no other blinking sources, no invented visual noise.
    d.ellipse((x+1,y+h-115,x+230,y+h+20),fill="#0B2318")
    d.ellipse((x+w-205,y-15,x+w-1,y+115),fill="#0C291C")
    bugs(im,phase,(x+24,y+22,w-48,h-44),74)
def state_index(t):return max(0,min(STEPS,int(t/DT)))
def frame(t):
    im=BGI.copy();d=ImageDraw.Draw(im)
    if t<2.7:
        lines(d,238,["CAN FIREFLIES","FIND ONE RHYTHM?"],60)
        i=state_index(t*1.15)
        # First four IDs only; their displayed phase is actual, order predefined not outcome-selected.
        # Predesignated IDs 0–3, layered focal subject and restrained push-in.
        for j,(x,y,size) in enumerate(((493,867,440),(190,650,184),(794,695,172),(721,1128,158))):
            sz=size+int(t*(18 if j==0 else 2))
            centered_bug(im,a[i,j],x,y,sz,POS[j][2])
        txt(d,1270,"Inspired by real synchronized flashing",35,MUTED)
        txt(d,1450,"Illustrated timing model",30,MUTED)
    elif t<6.0:
        lines(d,238,["EACH LIGHT HAS","ITS OWN BEAT"],60)
        i=state_index(3+(t-2.7)*1.2)
        panel(im,a[i],77,533,832,670)
        txt(d,1310,"Random starting phases and slightly",34,WHITE)
        txt(d,1361,"different natural frequencies",34,WHITE)
        txt(d,1467,"48 idealized oscillators",30,MUTED)
    elif t<9.4:
        lines(d,218,["100 PAIRED","RANDOM TRIALS"],62)
        txt(d,407,"Same 48 lights, same random clocks",37,WHITE)
        for y,phase,label in ((520,a[0],"No coupling"),(1003,b[0],"Mutual timing adjustment")):
            txt(d,y-34,label,35,WHITE,True)
            panel(im,phase,77,y,832,380)
        txt(d,1468,"Only their interaction changes.",35,MUTED)
    elif t<17.8:
        i=state_index((t-9.4)/8.4*STEPS*DT)
        txt(d,208,"ACTUAL FIRST PAIRED TRIAL",45,WHITE,True)
        txt(d,283,f"Model time: {i*DT:.1f}s",36,MUTED)
        txt(d,344,"Agreement: 0 dispersed • 1 aligned",31,MUTED)
        for y,phase,label,metric,col in ((432,a[i],"No coupling",ar[i],CYAN),(974,b[i],"Mutual timing adjustment",br[i],AMBER)):
            txt(d,y-31,label,34,WHITE,True,x=335)
            txt(d,y-31,f"R = {metric:.2f}",38,col,True,x=778)
            panel(im,phase,77,y,832,446)
        txt(d,1499,"Actual phase controls every light.",30,MUTED)
    else:
        lines(d,220,["THE GROUP","FELL IN STEP"],64)
        txt(d,407,"Mean timing agreement (0 to 1)",37,MUTED)
        txt(d,481,"Last 4 model seconds · 100 paired trials",29,MUTED)
        txt(d,609,"Uncoupled",40,WHITE)
        txt(d,699,f"{R['uncoupled_mean_R']:.3f}",90,CYAN,True)
        txt(d,840,"Interaction enabled",40,WHITE)
        txt(d,929,f"{R['coupled_mean_R']:.3f}",90,AMBER,True)
        d.line((218,1040,769,1040),fill="#355545",width=2)
        txt(d,1131,f"{R['mean_delta_R']:+.3f}",72,WHITE,True)
        txt(d,1220,"mean increase in agreement",36,MUTED)
        txt(d,1340,f"{R['increased']} of {TRIALS} trials increased",41,AMBER,True)
        txt(d,1455,"Idealized model, not a firefly study",32,MUTED)
    return im
SCRIPT=[
 (0,2.65,"Can fireflies find one rhythm?"),
 (2.7,3.24,"Each light has its own beat."),
 (6,3.34,"We ran one hundred matched trials."),
 (9.4,8.35,"Same starting clocks. One group can adjust its timing. Zero is scattered. One is in step."),
 (17.8,6.12,"Timing agreement rose in every trial. This is only a model.")]
RATE=44100
def readwav(p):
    with wave.open(str(p),"rb") as f:
        assert f.getframerate()==RATE and f.getnchannels()==1 and f.getsampwidth()==2
        return np.frombuffer(f.readframes(f.getnframes()),dtype="<i2").astype(float)/32768
def wav(p,arr):
    with wave.open(str(p),"wb") as f:
        f.setparams((1,2,RATE,0,"NONE","not compressed"));f.writeframes((np.clip(arr,-1,1)*32767).astype("<i2").tobytes())
def synth():
    voice=np.zeros(RATE*DURATION)
    for i,(start,window,line) in enumerate(SCRIPT):
        script=OUT/f"speech-{i}.txt";script.write_text(line);raw=OUT/f"voice-{i}.wav"
        subprocess.run(["ffmpeg","-y","-v","error","-f","lavfi","-i",f"flite=textfile={script}:voice=rms","-ar",str(RATE),"-ac","1",str(raw)],check=True)
        data=readwav(raw)
        if len(data)/RATE>window-.06:
            speed=(len(data)/RATE)/(window-.06);adj=OUT/f"voice-{i}-fit.wav"
            subprocess.run(["ffmpeg","-y","-v","error","-i",str(raw),"-af",f"atempo={min(1.95,speed):.6f}","-ar",str(RATE),"-ac","1",str(adj)],check=True)
            data=readwav(adj)
        if len(data)>int(window*RATE):raise RuntimeError("Narration exceeds scene")
        data*=.106/max(np.sqrt(np.mean(data**2)),1e-7);idx=int(start*RATE)
        voice[idx:idx+len(data)]+=np.clip(data,-.7,.7)
    # Original very soft filtered noise as atmospheric woodland air, no recorded animal sounds/music.
    rand=np.random.default_rng(SEED)
    bed=np.convolve(rand.normal(size=len(voice)),np.ones(55)/55,mode="same")
    bed*=.007/max(np.sqrt(np.mean(bed**2)),1e-8)
    fade=np.minimum(1,np.arange(len(voice))/(RATE*.2))*np.minimum(1,np.arange(len(voice))[::-1]/(RATE*.3));bed*=fade
    wav(OUT/"narration.wav",voice);wav(OUT/"ambient.wav",bed);wav(OUT/"sound.wav",voice+bed)
synth()
mp4=OUT/"firefly.mp4"
cmd=["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-i",str(OUT/"sound.wav"),"-c:v","libx264","-preset","veryfast","-crf","20","-pix_fmt","yuv420p","-c:a","aac","-b:a","128k","-af","loudnorm=I=-17.5:TP=-2.5:LRA=7","-ar","48000","-movflags","+faststart","-shortest",str(mp4)]
p=subprocess.Popen(cmd,stdin=subprocess.PIPE)
for i in range(DURATION*FPS):
    im=frame(i/FPS)
    if i in (30,120,220,400,650):im.save(OUT/f"frame-{i}.png")
    p.stdin.write(im.tobytes())
p.stdin.close()
if p.wait():raise RuntimeError("Encode failed")
R["asset_sha256"]=hashlib.sha256(mp4.read_bytes()).hexdigest();R["renderer_version"]="firefly-dim-woods-v1";R["speech_script"]=[line for _,_,line in SCRIPT]
R["caption"]="We ran 100 matched simulations of 48 phase oscillators, inspired by synchronous fireflies. Mean timing agreement rose from 0.130 without coupling to 0.968 with mutual phase interaction (+0.838), averaging model seconds 12–16. The increase occurred in all 100 trials. This idealized model is not an animal experiment."
(OUT/"manifest.json").write_text(json.dumps(R,indent=2))
print(R["asset_sha256"],R["uncoupled_mean_R"],R["coupled_mean_R"],R["mean_delta_R"])
