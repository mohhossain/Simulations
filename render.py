"""Render actual computed experiments to silent 9:16 H.264 MP4 and JSON metrics."""
import argparse, json, math, subprocess
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from simulations.pendulum import model as pendulum
from simulations.monte_carlo_pi import model as pi
from simulations.three_body import model as gravity

BG=(8,13,26); WHITE=(237,244,255); MUTED=(148,166,194)
COLORS=[(80,220,255),(244,113,255),(255,195,84)]
def font(size):
    try: return ImageFont.truetype("DejaVuSans-Bold.ttf",size)
    except OSError: return ImageFont.load_default(size=size)

def render(kind,output,width=1080,seconds=24,fps=30):
    w=width; h=w*16//9; frames=seconds*fps
    if w%2 or h%2: raise ValueError("Even dimensions required")
    out=Path(output); out.parent.mkdir(parents=True,exist_ok=True)
    process=subprocess.Popen(["ffmpeg","-hide_banner","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{w}x{h}","-r",str(fps),"-i","-","-an","-c:v","libx264","-preset","fast","-crf","20","-pix_fmt","yuv420p","-movflags","+faststart",str(out)],stdin=subprocess.PIPE)
    scale=w/1080
    def text(draw,s,x,y,size=42,fill=WHITE):
        draw.text((x*scale,y*scale),s,fill=fill,font=font(round(size*scale)),anchor="mt")
    def base(title,subtitle):
        im=Image.new("RGB",(w,h),BG); d=ImageDraw.Draw(im)
        text(d,"SIMULATIONS  /  COMPUTATIONAL LAB",540,145,29,MUTED)
        text(d,title,540,220,58)
        text(d,subtitle,540,310,36,MUTED)
        return im,d
    def xy(x,y): return round(x*scale),round(y*scale)
    def dot(d,x,y,r,color):
        d.ellipse([xy(x-r,y-r),xy(x+r,y+r)],fill=color)
    results={"experiment":kind,"frames":frames,"fps":fps,"width":w,"height":h}
    try:
        if kind=="pendulum":
            for index,y in enumerate(pendulum.simulate(frames)):
                im,d=base("A 0.001° difference","1,000 frictionless double pendulums")
                p,q=pendulum.endpoints(y)
                for j in range(0,len(y),2):
                    col=(int(65+125*j/999),int(210-95*j/999),245)
                    x1,y1=540+240*p[j,0],850+240*p[j,1]; x2,y2=540+240*q[j,0],850+240*q[j,1]
                    d.line([xy(540,850),xy(x1,y1),xy(x2,y2)],fill=col,width=max(1,round(scale)))
                    dot(d,x2,y2,3,col)
                spread=float(np.max(np.linalg.norm(q-q[0],axis=1)))
                text(d,f"Endpoint separation: {spread:.3f} lengths",540,1535,40)
                text(d,f"Model time: {(index+1)*.06:.1f}  |  RK4",540,1608,31,MUTED)
                process.stdin.write(im.tobytes())
            results.update(initial_angle_spread_deg=.001,final_endpoint_spread_lengths=spread,integrator="RK4")
        elif kind=="monte_carlo_pi":
            points,inside,cumulative=pi.run()
            plot=Image.new("RGB",(w,h),BG); pd=ImageDraw.Draw(plot); previous=0
            for index in range(frames):
                n=(index+1)*len(points)//frames
                # Plot a deterministic subset for clarity; estimate uses all points.
                for j in range(previous+(20-previous%20)%20,n,20):
                    x,z=points[j]; dot(pd,540+400*x,940+400*z,1.6,COLORS[0] if inside[j] else COLORS[1])
                previous=n
                im,d=base("Can randomness find pi?","1,000,000 uniformly random points")
                im.paste(plot.crop((0,int(500*scale),w,int(1380*scale))),(0,int(500*scale))); d=ImageDraw.Draw(im)
                d.rectangle([xy(140,540),xy(940,1340)],outline=MUTED,width=max(1,round(2*scale)))
                d.ellipse([xy(140,540),xy(940,1340)],outline=WHITE,width=max(1,round(2*scale)))
                estimate=4*int(cumulative[n-1])/n
                text(d,f"pi ≈ {estimate:.6f}",540,1460,68)
                text(d,f"{n:,} samples  |  4 × inside / total",540,1550,36,MUTED)
                text(d,"Displaying every 20th point",540,1610,28,MUTED)
                process.stdin.write(im.tobytes())
            results.update(samples=len(points),seed=2026,pi_estimate=estimate,absolute_error=abs(estimate-math.pi))
        elif kind=="three_body":
            initial_p,initial_v=gravity.initial(); e0=gravity.energy(initial_p,initial_v)
            trail=[]; max_drift=0.
            for index,(p,v) in enumerate(gravity.simulate(frames)):
                trail.append(p); trail=trail[-240:]
                im,d=base("Three stars. One orbit.","An exacting balance of mutual gravity")
                for j,col in enumerate(COLORS):
                    coords=[xy(540+380*a[j,0],940-380*a[j,1]) for a in trail]
                    if len(coords)>1:d.line(coords,fill=col,width=max(1,round(4*scale)))
                    dot(d,540+380*p[j,0],940-380*p[j,1],14,col)
                e=gravity.energy(p,v); max_drift=max(max_drift,abs((e-e0)/e0))
                text(d,"The figure-eight solution",540,1480,52)
                text(d,f"Model time: {(index+1)*.024:.2f}  |  Equal masses",540,1560,31,MUTED)
                text(d,f"Energy drift: {max_drift:.2e}  |  Newtonian gravity",540,1620,29,MUTED)
                process.stdin.write(im.tobytes())
            results.update(initial_energy=e0,max_relative_energy_drift=max_drift,integrator="velocity Verlet")
        else: raise ValueError(kind)
    finally:
        process.stdin.close()
        code=process.wait()
    if code: raise RuntimeError(f"FFmpeg exited {code}")
    out.with_suffix(".json").write_text(json.dumps(results,indent=2)+"\n")
    return results
if __name__=="__main__":
    a=argparse.ArgumentParser(); a.add_argument("experiment",choices=["pendulum","monte_carlo_pi","three_body"]); a.add_argument("--output",required=True); a.add_argument("--width",type=int,default=1080); a.add_argument("--seconds",type=int,default=24); a.add_argument("--fps",type=int,default=30)
    args=a.parse_args(); print(render(args.experiment,args.output,args.width,args.seconds,args.fps))
