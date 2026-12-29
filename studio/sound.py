"""Non-musical event sonification: dry clicks and outcome impacts, no samples/music."""
import wave
import numpy as np


def write_events(path, seconds, events, seed, rate=48000):
    rng = np.random.default_rng(seed ^ 0xA5A5); out = np.zeros(int(seconds*rate), dtype=np.float32)
    def impact(at, strength, kind):
        start = int(at*rate); length = min(int((0.30 if kind=='reveal' else 0.07)*rate),len(out)-start)
        if length <= 0 or start < 0: return
        t=np.arange(length)/rate
        noise=rng.standard_normal(length); noise[1:]-=.8*noise[:-1]
        env=(1-np.exp(-t*450))*np.exp(-t*(16 if kind=='reveal' else 65))
        click=(0.42*noise + (0.45*np.sin(2*np.pi*(110 if kind=='reveal' else 400)*t)))*env
        out[start:start+length]+=strength*click
    for at, strength, kind in events: impact(at,strength,kind)
    # Short edge fades and conservative peak level. FFmpeg adjusts final loudness.
    fade=min(int(rate*.025),len(out)//2); out[:fade]*=np.linspace(0,1,fade); out[-fade:]*=np.linspace(1,0,fade)
    peak=max(float(np.max(np.abs(out))),1e-9); out*=min(1,.7/peak)
    pcm=np.asarray(np.clip(out,-1,1)*32767,dtype='<i2')
    with wave.open(str(path),'wb') as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(rate); f.writeframes(pcm.tobytes())
