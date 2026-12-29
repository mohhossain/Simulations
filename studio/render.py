"""Render Vortheory 9:16 science/everyday clips with original data sonification."""
import argparse, hashlib, json, math, secrets, subprocess, tempfile
from pathlib import Path
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from studio import models
from studio.sound import write_events

BG='#080D1A'; PANEL='#111D30'; GRID='#23374D'; CYAN='#13E3F2'; AMBER='#FFB84D'; VIOLET='#A78BFA'; WHITE='#EAF4FF'; MUTED='#91A8C1'
CATALOG={
    'checkout':('EVERYDAY / QUEUES','Which checkout line\nis actually faster?','Same 180 shoppers. Same service times.','Random arrivals and service times'),
    'birthdays':('EVERYDAY / CHANCE','23 strangers.\nSame birthday?','1,500 random groups of 23 people.','Independent birthdays; 365 equally likely days'),
    'pi':('SCIENCE / RANDOMNESS','Can random dots\nfind the number pi?','1 million points inside a square.','Independent uniform samples; circle area ratio'),
}


def render(kind, output, seed=None, width=1080, seconds=24, fps=30):
    seed=secrets.randbits(32) if seed is None else seed
    if seed<0 or seed>=2**32: raise ValueError('seed must be unsigned 32-bit')
    if width%18 or seconds<6 or fps<1: raise ValueError('width multiple of 18, duration >=6 s, fps positive')
    frames=int(seconds*fps); s=width/1080; height=width*16//9
    out=Path(output);out.parent.mkdir(parents=True,exist_ok=True)
    rng=np.random.default_rng(seed)
    model={'checkout':models.checkout,'birthdays':models.birthdays,'pi':models.pi_points}[kind](seed)
    category,hook,sub,assumption=CATALOG[kind]
    reveal=seconds*.80; events=[]; last_event=-1.; last_metric=None
    @lru_cache(maxsize=64)
    def font(size, bold): return ImageFont.truetype('DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf',max(9,round(s*size)))
    def xy(x,y): return (round(s*x),round(s*y))
    def text(d,t,x,y,size=44,color=WHITE,bold=False,limit=810):
        # Each line is independently measured against the interactive safe zone.
        for line in str(t).split('\n'):
            z=size; f=font(z,bold)
            while d.textlength(line,font=f)>s*limit and z>28:
                z-=2; f=font(z,bold)
            if d.textlength(line,font=f)>s*limit: raise ValueError('text exceeds safe area')
            d.text(xy(x,y),line,font=f,fill=color,anchor='lt'); y+=z*1.13
    def rect(d,box,fill,outline=None,r=0):
        box=[xy(box[0],box[1]),xy(box[2],box[3])]
        if r:d.rounded_rectangle(box,radius=max(1,round(r*s)),fill=fill,outline=outline,width=max(1,round(2*s)))
        else:d.rectangle(box,fill=fill,outline=outline,width=max(1,round(2*s)))
    def dot(d,x,y,r,c): d.ellipse([xy(x-r,y-r),xy(x+r,y+r)],fill=c)
    def line(d,pts,c,w=2): d.line([xy(*p) for p in pts],fill=c,width=max(1,round(w*s)))
    def layout(t):
        im=Image.new('RGB',(width,height),BG);d=ImageDraw.Draw(im)
        # Safe content column (x 72..906, y 158..1530); deliberate empty mobile overlay space.
        dot(d,90,180,9,CYAN); text(d,'VORTHEORY',114,162,33,CYAN,True)
        text(d,category,72,236,31,MUTED,True)
        text(d,hook,72,301,76,WHITE,True)
        text(d,sub,72,495,38,MUTED)
        rect(d,(72,568,906,1205),PANEL,r=34)
        rect(d,(72,1240,906,1480),PANEL,r=28)
        rect(d,(72,1512,906,1522),GRID,r=5)
        progress=max(.01,min(1,t/seconds)); rect(d,(72,1512,72+834*progress,1522),CYAN,r=5)
        text(d,'SIMULATED • MODEL, NOT A FORECAST',72,1550,28,MUTED,True)
        return im,d
    # All conclusions use complete model data; reveal remains on screen for final 20%.
    if kind=='checkout':
        n=model['n']; a=model['separate_wait']; b=model['shared_wait']
        result={'customers':n,'mean_wait_separate_min':float(a.mean()),'mean_wait_shared_min':float(b.mean()),'assumptions':assumption,'parameters':{'servers':3,'mean_interarrival_minutes':.48,'service_minutes':[.8,2.0]}}
    elif kind=='birthdays':
        n=model['n']; c=model['collisions']; result={'groups':n,'people_per_group':23,'collision_rate':float(c.mean()),'assumptions':assumption,'parameters':{'days':365}}
    else:
        n=model['n']; p=model['points']; inside=model['inside']; cum=model['cumulative']; estimate=float(4*cum[-1]/n);result={'samples':n,'pi_estimate':estimate,'absolute_error':abs(estimate-math.pi),'assumptions':assumption,'parameters':{'sample_bounds':[-1,1]}}
        pts_img=Image.new('RGB',(width,height),PANEL); pd=ImageDraw.Draw(pts_img); old=0
    with tempfile.TemporaryDirectory() as td:
        raw=Path(td)/'visual.mp4';wav=Path(td)/'event.wav'
        enc=subprocess.Popen(['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{width}x{height}','-r',str(fps),'-i','-','-an','-c:v','libx264','-preset','veryfast','-crf','19','-pix_fmt','yuv420p',str(raw)],stdin=subprocess.PIPE)
        try:
            for i in range(frames):
                t=i/fps;progress=np.clip((t-seconds*.075)/(seconds*.725),0,1);k=max(1,int(n*progress));im,d=layout(t)
                if kind=='checkout':
                    # Cumulative means (same arrival stream) shown as a paired horizontal chart.
                    va=float(a[:k].mean());vb=float(b[:k].mean());scale=max(1,float(np.max(np.cumsum(a)/np.arange(1,n+1))),float(np.max(np.cumsum(b)/np.arange(1,n+1))))
                    text(d,'SEPARATE LINES',110,610,36,VIOLET,True);text(d,'ONE SHARED LINE',110,875,36,CYAN,True)
                    now=float(model['arrivals'][k-1])
                    for row,policy,col in [(670,'separate',VIOLET),(935,'shared',CYAN)]:
                        waiting=(model['arrivals']<=now)&(model[policy]>now)
                        for j in range(3):
                            x=155+j*130;rect(d,(x-22,row-19,x+22,row+19),GRID,r=8)
                            active=(model[policy]<=now)&(model[policy]+model['service']>now)&(model[policy+'_servers']==j)
                            if active.any():dot(d,x,row,11,col)
                        count=int(waiting.sum());text(d,f'{count} waiting',585,row-18,32,col,True,limit=260)
                        for j in range(min(24,count)):dot(d,110+j*30,row+34,8,col)
                    for y,v,c in [(735,va,VIOLET),(1000,vb,CYAN)]:
                        rect(d,(110,y,868,y+55),GRID,r=20);rect(d,(110,y,110+max(4,758*v/scale),y+55),c,r=20)
                        text(d,f'{v:.2f} min',110,y+66,42,WHITE,True)
                    title=f'{k:,} / {n:,} shoppers';detail='Average modeled wait per shopper'
                    if t>=reveal:
                        faster='Shared' if vb<va else 'Separate';title=f'{faster} line: {abs(va-vb):.2f} min less';detail='Average difference in this random run'
                    metric=k
                elif kind=='birthdays':
                    c=model['collisions']; m=int(c[:k].sum()); ratio=m/k
                    # One dot per completed trial, amber = birthday collision.
                    for j in range(k):
                        x=112+(j%50)*15.0;y=630+(j//50)*17.0;dot(d,x,y,5.4,AMBER if c[j] else CYAN)
                    text(d,'MATCH',112,1155,30,AMBER,True);text(d,'NO MATCH',360,1155,30,CYAN,True)
                    title=f'{100*ratio:.1f}% had a match';detail=f'{m:,} of {k:,} random groups';metric=m
                else:
                    # Render a fixed random point subsample; estimator uses every draw.
                    for j in range(old+(25-old%25)%25,k,25):
                        x,y=p[j];dot(pd,489+280*x,886+280*y,1.8,CYAN if inside[j] else VIOLET)
                    old=k; im.paste(pts_img.crop((*xy(209,606),*xy(769,1166))),xy(209,606));d=ImageDraw.Draw(im)
                    rect(d,(209,606,769,1166),None,GRID);d.ellipse([xy(209,606),xy(769,1166)],outline=WHITE,width=max(1,round(3*s)))
                    val=4*int(cum[k-1])/k;title=f'π ≈ {val:.5f}';detail=f'{k:,} samples · showing every 25th';metric=k
                text(d,title,110,1280,68,WHITE,True,limit=750);text(d,detail,110,1390,37,MUTED,limit=750)
                if t<reveal and metric!=last_metric and t-last_event>=.19:
                    strength=min(.19,.065+abs((metric-(last_metric or 0)))/max(1,n)*.7);events.append((t,strength,'tick'));last_event=t;last_metric=metric
                if i==round(reveal*fps): events.append((t,.38,'reveal'))
                enc.stdin.write(im.tobytes())
        finally:
            enc.stdin.close();status=enc.wait()
        if status:raise RuntimeError('visual encoding failed')
        write_events(wav,seconds,events,seed)
        subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-i',str(raw),'-i',str(wav),'-c:v','copy','-af','loudnorm=I=-18:TP=-2.5:LRA=11','-c:a','aac','-b:a','128k','-ar','48000','-movflags','+faststart','-shortest',str(out)],check=True)
    result.update(experiment=kind,seed=seed,model_version='studio-v1',frames=frames,width=width,height=height,fps=fps,seconds=seconds,sha256=hashlib.sha256(out.read_bytes()).hexdigest(),audio='original non-musical event sonification',randomness='fresh independent seed unless explicitly supplied')
    out.with_suffix('.json').write_text(json.dumps(result,indent=2)+'\n');return result

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('experiment',choices=CATALOG);a.add_argument('--output',required=True);a.add_argument('--seed',type=int);a.add_argument('--width',type=int,default=1080);a.add_argument('--seconds',type=int,default=24);a.add_argument('--fps',type=int,default=30);args=a.parse_args();print(render(args.experiment,args.output,args.seed,args.width,args.seconds,args.fps))
