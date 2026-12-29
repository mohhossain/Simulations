"""Script-led birthday-paradox proof of style; preserves the original stochastic trial.
Run: python -m studio.story_birthday --output output/story.mp4
Mux separately with original commissioned narration and music. No brand overlays.
"""
import argparse, datetime as dt, itertools, math, subprocess
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageColor, ImageFilter
from functools import lru_cache
from studio.models import birthdays

W,H,FPS=1080,1920,30
SEED=3509334859
M=birthdays(SEED)
GROUPS=M['groups']; MATCH=M['collisions']; N=len(MATCH); COUNT=int(MATCH.sum())
P=1-math.prod((365-i)/365 for i in range(23))
PAIRS=list(itertools.combinations(range(23),2))
CYAN=(58,235,240); GOLD=(255,177,72); WHITE=(233,244,247); MUTED=(135,163,175)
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
# 2.5D ceramic tokens: directional diffuse and specular lighting, contact shadow,
# embossed medallion, sculpted face/hair and torso. Original procedural artwork.
def shade_sphere(canvas,center,r,base,light=(-.48,-.65,.59),metal=False):
    rgb=np.array(ImageColor.getrgb(base) if isinstance(base,str) else base,dtype=float)
    n=int(r*2+2); yy,xx=np.mgrid[:n,:n]; X=(xx-r)/r;Y=(yy-r)/r
    z=np.sqrt(np.maximum(0,1-X*X-Y*Y));mask=(X*X+Y*Y<=1)
    l=np.array(light);l=l/np.linalg.norm(l)
    diffuse=np.maximum(0,X*l[0]+Y*l[1]+z*l[2])
    half=l+np.array([0,0,1]);half/=np.linalg.norm(half)
    spec=np.maximum(0,X*half[0]+Y*half[1]+z*half[2])**(26 if metal else 14)
    rim=(1-z)**2*np.maximum(0, X*.7-Y*.5)
    rgb_out=np.clip(rgb[None,None,:]*(.19+.85*diffuse[:,:,None])+spec[:,:,None]*(165 if metal else 69)+rim[:,:,None]*np.array([18,105,116]),0,255)
    out=np.dstack((rgb_out,mask*255)).astype(np.uint8);pic=Image.fromarray(out,'RGBA')
    canvas.alpha_composite(pic,(int(center[0]-r),int(center[1]-r)))

@lru_cache(maxsize=100)
def token(i,hot):
    sz=360;im=Image.new('RGBA',(sz,sz));d=ImageDraw.Draw(im)
    # Soft contact shadow extends behind the beveled disc.
    sh=Image.new('RGBA',(sz,sz));sd=ImageDraw.Draw(sh)
    sd.ellipse((23,32,347,355),fill=(0,0,0,220));im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(12)))
    edge=(255,177,72) if hot else (55,124,141)
    d.ellipse((12,19,348,350),fill=(2,5,8))
    d.ellipse((12,11,348,341),fill=(16,27,31),outline=edge,width=5)
    shade_sphere(im,(180,174),155,(21,39,47),metal=True)
    d=ImageDraw.Draw(im)
    d.arc((20,20,340,331),187,310,fill=(96,182,194) if not hot else (255,222,155),width=3)
    # Sculpt torso from a lit ellipsoid, cropped by the medallion boundary.
    body=Image.new('RGBA',(sz,sz));shade_sphere(body,(180,249),110,COATS[(i*5)%len(COATS)])
    mask=Image.new('L',(sz,sz));md=ImageDraw.Draw(mask);md.ellipse((25,23,335,328),fill=255)
    body.putalpha(Image.fromarray(np.minimum(np.asarray(body.getchannel('A')),np.asarray(mask)).astype(np.uint8)))
    im.alpha_composite(body)
    d=ImageDraw.Draw(im);d.rounded_rectangle((151,173,209,232),radius=18,fill=SKIN[i%len(SKIN)])
    shade_sphere(im,(180,139),79,SKIN[i%len(SKIN)])
    d=ImageDraw.Draw(im)
    hair=['#242630','#463023','#171c23','#61412f'][i%4]
    d.pieslice((99,57,261,222),181,360,fill=hair)
    d.arc((105,63,252,198),190,285,fill=mix(ImageColor.getrgb(hair),(128,157,164),.3),width=5)
    if i%3==0:shade_sphere(im,(159,67),35,hair)
    d=ImageDraw.Draw(im)
    for u in [-24,24]:
        d.ellipse((180+u-6,136,180+u+6,149),fill=(26,19,22))
        d.ellipse((180+u-3,137,180+u,140),fill=(230,234,224))
    d.arc((161,153,199,176),5,150,fill=(91,47,40),width=4)
    if hot:
        d.ellipse((287,19,342,74),fill=(58,34,14),outline=GOLD,width=4)
        shade_sphere(im,(314,46),22,GOLD,metal=True)
    return im

@lru_cache(maxsize=1800)
def scaled_token(i,hot,size):
    return token(i,hot).resize((size,size),Image.Resampling.LANCZOS)

def person(d,x,y,s,i,hot=False):
    size=max(4,2*round(s/2));pic=scaled_token(i,hot,size)
    d._image.paste(pic,(int(x-size/2),int(y-size/2)),pic)

def panel(d,box,hot=False):
    x,y,X,Y=map(int,box);edge=(167,102,43) if hot else (40,76,87)
    rr(d,(x+8,y+12,X+8,Y+12),22,(0,0,0))
    rr(d,(x,y+8,X,Y+8),22,(4,8,11))
    rr(d,(x,y,X,Y),22,(9,17,21),edge,2)
    line(d,[(x+20,y+2),(X-20,y+2)],(121,88,48) if hot else (31,66,80),2)

# Near-black studio, teal key light and distant amber rim light; fine film grain.
yy,xx=np.mgrid[0:H,0:W]
key=np.exp(-(((xx-310)/660)**2+((yy-650)/950)**2)*2)
rim=np.exp(-(((xx-1010)/470)**2+((yy-1260)/840)**2)*2)
noise=np.random.default_rng(314).integers(0,3,(H,W))
bg=np.stack([np.clip(2+5*key+8*rim+noise,0,255),np.clip(3+17*key+4*rim+noise,0,255),np.clip(6+22*key+7*rim+noise,0,255)],axis=-1).astype(np.uint8)
BASE=Image.fromarray(bg)
del yy,xx,key,rim,noise,bg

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
        # Perspective stage with a beveled front edge.
        d.polygon([(174,485),(906,485),(1020,1400),(60,1400)],fill=(7,15,20))
        d.polygon([(60,1400),(1020,1400),(1000,1434),(80,1434)],fill=(2,6,9))
        line(d,[(174,485),(906,485),(1020,1400),(60,1400),(174,485)],(38,86,97),3)
        for j in range(5):
            y=548+j*183;w=365+j*21;line(d,[(540-w,y),(540+w,y)],(13,35,42),2)
        for j in range(6):line(d,[(174+j*146,485),(60+j*192,1400)],(13,35,42),2)
        for i in range(23):
            row,col=divmod(i,5);x=540+((col-2)*(140+row*9))*zoom;y=584+row*166
            if i>=20:x=540+(i-21)*165*zoom
            k=smooth((sec-i*.042)/.46)
            if k>0:person(d,x,y,(103+row*8)*k,i)
        t(d,'Would you bet against it?',540,1501,47,WHITE,False)
    elif sec<7:
        p=smooth((sec-3.6)/.55); t(d,'365 DAYS',540,245,98,CYAN)
        t(d,'Only 23 people.',540,360,52,WHITE,False)
        # Calendar wall: first observed simulated room, all exact birthdays.
        g=GROUPS[0]; highlighted=set(map(int,g)); reveal=int(365*p)
        for i in range(reveal):
            row,col=divmod(i,19);x=93+col*47;y=495+row*39
            colr=CYAN if i in highlighted else (42,72,92)
            rr(d,(x+3,y+5,x+34,y+31),5,(0,0,0));rr(d,(x,y,x+32,y+26),5,colr);line(d,[(x+4,y+2),(x+27,y+2)],mix(colr,WHITE,.27),2)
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
        ell(d,center[0]+7,center[1]+13,177,(0,0,0));ell(d,*center,171,(5,14,19),(83,181,193),3);d.arc((372,772,708,1108),205,320,fill=CYAN,width=5)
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
            panel(d,(x-83,y-65,x+83,y+83),hot)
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
            rr(d,(x+2,y+3,x+14,y+13),2,(0,0,0));rr(d,(x,y,x+12,y+10),2,c);line(d,[(x+2,y+1),(x+10,y+1)],mix(c,WHITE,.20),1)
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
