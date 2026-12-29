"""Script-led birthday-paradox proof of style; preserves the original stochastic trial.
Run: python -m studio.story_birthday --output output/story.mp4
Mux separately with original commissioned narration and music. No brand overlays.
"""
import argparse, datetime as dt, itertools, math, subprocess
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from studio.models import birthdays

W,H,FPS=1080,1920,30
SEED=3509334859
M=birthdays(SEED)
GROUPS=M['groups']; MATCH=M['collisions']; N=len(MATCH); COUNT=int(MATCH.sum())
P=1-math.prod((365-i)/365 for i in range(23))
PAIRS=list(itertools.combinations(range(23),2))
CYAN=(87,242,242); GOLD=(255,182,79); WHITE=(239,248,255); MUTED=(144,172,195)
SKIN=['#d6a47a','#9f694d','#f5c7a5','#704831','#e6b692','#b78061']
COATS=['#2e7d8f','#734c8d','#a57539','#4d7195','#396c67','#a95857']
FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
REG='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
fonts={}
def f(n,b=True):
    key=(int(n),b)
    if key not in fonts: fonts[key]=ImageFont.truetype(FONT if b else REG,key[0])
    return fonts[key]
def smooth(x): x=max(0,min(1,x)); return x*x*(3-2*x)
def t(d,s,x,y,n=48,c=WHITE,b=True,anchor='mm'):
    d.text((int(x),int(y)),s,font=f(n,b),fill=c,anchor=anchor,stroke_width=0)
def line(d,points,c,width=3): d.line([(int(x),int(y)) for x,y in points],fill=c,width=width)
def ell(d,x,y,r,c,outline=None,width=1): d.ellipse((x-r,y-r,x+r,y+r),fill=c,outline=outline,width=width)
def rr(d,box,r,fill,outline=None,width=1): d.rounded_rectangle(tuple(map(int,box)),radius=r,fill=fill,outline=outline,width=width)
def mix(a,b,p):return tuple(int(x+(y-x)*p) for x,y in zip(a,b))
def date(day):return (dt.date(2025,1,1)+dt.timedelta(days=int(day))).strftime('%b %d').upper()
def duplicates(g):return {int(x) for x in g if list(g).count(x)>1}
# One persistent stylized cast: faces, hairstyles, jackets, bodies, highlights.
def person(d,x,y,s,i,hot=False):
    q=s/100; skin=SKIN[i%len(SKIN)]; coat=COATS[(i*5)%len(COATS)]; edge=GOLD if hot else (41,89,108)
    def e(dx,dy,r,c,o=None,w=1):ell(d,x+dx*q,y+dy*q,r*q,c,o,max(1,int(w*q)))
    e(0,4,49,(9,23,39),edge,2)
    rr(d,(x-33*q,y+6*q,x+33*q,y+43*q),int(22*q),coat)
    rr(d,(x-9*q,y-2*q,x+9*q,y+16*q),max(1,int(5*q)),skin)
    e(0,-13,24,skin)
    d.pieslice((x-25*q,y-40*q,x+25*q,y+11*q),181,360,fill=['#292b39','#493023','#16191f','#61412f'][i%4])
    if i%3==0: e(-5,-34,10,['#292b39','#493023','#16191f','#61412f'][i%4])
    for u in [-7,7]: e(u,-12,2.1,(39,28,29))
    line(d,[(x-5*q,y-2*q),(x+5*q,y-2*q)],(95,57,51),max(1,int(1.8*q)))
    if hot:e(36,-36,9,GOLD)
# Gradient and precise but restrained film texture.
yy,xx=np.mgrid[0:H,0:W]
r=np.sqrt(((xx-500)/900)**2+((yy-700)/1450)**2)
noise=np.random.default_rng(314).integers(0,5,(H,W))
bg=np.stack([np.clip(12+12*(1-r)+noise,0,255),np.clip(17+24*(1-r)+noise,0,255),np.clip(33+35*(1-r)+noise,0,255)],axis=-1).astype(np.uint8)
BASE=Image.fromarray(bg)
del yy,xx,r,noise,bg

def frame(sec):
    im=BASE.copy();d=ImageDraw.Draw(im)
    # Light streaks: transition motion tied to the edit, no generic dashboard chrome.
    for i in range(13):
        x=(i*193+sec*13)%W;y=(i*251+sec*9)%H
        ell(d,x,y,2,(34,65,80))
    if sec<3.6:
        p=smooth(sec/1.1); zoom=1+.045*sec
        t(d,'23 STRANGERS',540,236,80)
        t(d,'SAME BIRTHDAY?',540,337,72,CYAN)
        # Overhead shot of a room filled by our subjects, with a push-in.
        rr(d,(102,495,978,1430),47,(13,31,47),(61,101,119),3)
        for i in range(23):
            row,col=divmod(i,5);x=540+((col-2)*165)*zoom;y=590+row*166
            if i>=20:x=540+(i-21)*165*zoom
            k=smooth((sec-i*.042)/.46)
            if k>0:person(d,x,y,112*k,i)
        t(d,'Would you bet against it?',540,1501,47,WHITE,False)
    elif sec<7:
        p=smooth((sec-3.6)/.55); t(d,'365 DAYS',540,245,98,CYAN)
        t(d,'Only 23 people.',540,360,52,WHITE,False)
        # Calendar wall: first observed simulated room, all exact birthdays.
        g=GROUPS[0]; highlighted=set(map(int,g)); reveal=int(365*p)
        for i in range(reveal):
            row,col=divmod(i,19);x=93+col*47;y=495+row*39
            colr=CYAN if i in highlighted else (42,72,92)
            rr(d,(x,y,x+32,y+26),5,colr)
        for i,a in enumerate(g[:5]):
            x=166+i*187;person(d,x,1360,105,i)
            t(d,date(a),x,1440,26,WHITE)
        t(d,'Each gets a random date.',540,1540,40,MUTED,False)
    elif sec<11.7:
        p=smooth((sec-7)/.95);n=min(253,int(253*smooth((sec-7.35)/3.55)))
        t(d,'EVERYONE',540,233,77)
        t(d,'WITH EVERYONE',540,326,71,CYAN)
        center=(540,940);radius=365
        pts=[(center[0]+radius*math.cos(-math.pi/2+i*2*math.pi/23),center[1]+radius*math.sin(-math.pi/2+i*2*math.pi/23)) for i in range(23)]
        for j,(a,b) in enumerate(PAIRS[:n]):
            line(d,[pts[a],pts[b]],(31,82,102) if j<n-4 else CYAN,2 if j<n-4 else 4)
        ell(d,*center,171,(9,20,33),(83,181,193),3)
        t(d,f'{n}',540,900,120,CYAN);t(d,'possible pairs',540,1000,34)
        for i,(x,y) in enumerate(pts):person(d,x,y,80,i)
        t(d,'Not just 23 chances.',540,1490,51,WHITE,False)
    elif sec<17.2:
        p=(sec-11.7)/5.5; k=min(N,max(1,int(N*p**2)+1));idx=k-1;g=GROUPS[idx];dup=duplicates(g)
        t(d,'SO WE SIMULATED',540,204,64)
        t(d,'1,500 RANDOM ROOMS',540,288,61,CYAN)
        t(d,f'ROOM {k:04d} / {N:,}',540,395,40,WHITE)
        # Each person's card displays the exact birthday drawn in the currently sampled room.
        for i,a in enumerate(g):
            row,col=divmod(i,5);x=150+col*195;y=520+row*164
            if i>=20:x=540+(i-21)*195
            hot=int(a) in dup
            rr(d,(x-83,y-65,x+83,y+83),18,(36,48,53) if hot else (14,30,44),GOLD if hot else (43,75,94),3 if hot else 1)
            person(d,x,y-13,82,i,hot)
            t(d,date(a),x,y+51,26,GOLD if hot else WHITE)
        t(d,'MATCH FOUND' if dup else 'NO MATCH IN THIS ROOM',540,1397,47,GOLD if dup else MUTED)
        # Actual cumulative room progress; no fabricated outcomes.
        rr(d,(110,1484,970,1501),8,(38,66,83))
        rr(d,(110,1484,110+860*k/N,1501),8,CYAN)
        t(d,'Each room: 23 random birthdays',540,1555,36,WHITE,False)
    elif sec<21:
        p=smooth((sec-17.2)/.8); t(d,'THE RESULT',540,232,70)
        # 1,500 exact trial results as mosaic of individual rooms.
        for i,m in enumerate(MATCH):
            row,col=divmod(i,50);x=105+col*17.4;y=480+row*15
            c=GOLD if m else (38,76,96)
            rr(d,(x,y,x+12,y+10),2,c)
        t(d,f'{COUNT:,} / {N:,}',540,1078,94,WHITE)
        t(d,'rooms had a match',540,1190,48,MUTED,False)
        t(d,f'{COUNT/N*100:.1f}%',540,1370,152,GOLD)
        t(d,'Just over half.',540,1518,48,WHITE)
    else:
        t(d,'THE BIRTHDAY',540,234,70)
        t(d,'PARADOX',540,343,111,CYAN)
        # Show second actual room's matching participants as subject payoff.
        idx=1; g=GROUPS[idx]; ds=duplicates(g)
        if not ds:idx=int(np.flatnonzero(MATCH)[0]);g=GROUPS[idx];ds=duplicates(g)
        day=min(ds);a,b=[i for i,v in enumerate(g) if v==day][:2]
        line(d,[(325,804),(755,804)],GOLD,11)
        person(d,325,804,310,a,True);person(d,755,804,310,b,True)
        t(d,date(day),325,1012,47,GOLD);t(d,date(day),755,1012,47,GOLD)
        t(d,f'{P*100:.1f}% theoretical chance',540,1230,48)
        t(d,'More pairs. More chances.',540,1395,48,CYAN)
        t(d,'Assumes 365 equally likely dates.',540,1505,34,MUTED,False)
    # Quick exposure accent on scene cuts.
    for cut in [3.6,7,11.7,17.2,21]:
        if 0<=sec-cut<.12:
            alpha=.12*(1-(sec-cut)/.12)
            im=Image.blend(im,Image.new('RGB',(W,H),(121,222,231)),alpha)
    return im

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);ap.add_argument('--stills',type=Path)
    args=ap.parse_args();args.output.parent.mkdir(parents=True,exist_ok=True)
    if args.stills:
        args.stills.mkdir(parents=True,exist_ok=True)
        for i,s in enumerate([1.7,5.3,10.5,13.9,19.1,22.5]):frame(s).resize((360,640)).save(args.stills/f'{i}.png')
    cmd=['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-an','-c:v','libx264','-preset','fast','-crf','20','-pix_fmt','yuv420p','-movflags','+faststart',str(args.output)]
    proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    for i in range(24*FPS):proc.stdin.write(frame(i/FPS).tobytes())
    proc.stdin.close()
    if proc.wait():raise RuntimeError('ffmpeg failed')
    print(f'{COUNT}/{N}, theoretical {P:.6f}, seed {SEED}')
if __name__=='__main__':main()
