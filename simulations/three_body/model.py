"""Newtonian three-body gravity; equal masses, G=1; velocity Verlet integration."""
import numpy as np

def acceleration(p):
    dif=p[None,:,:]-p[:,None,:]
    r2=np.sum(dif*dif,axis=-1)
    np.fill_diagonal(r2,np.inf)
    return np.sum(dif/r2[:,:,None]**1.5,axis=1)

def energy(p,v):
    return .5*np.sum(v*v)-sum(1/np.linalg.norm(p[i]-p[j]) for i in range(3) for j in range(i+1,3))

def initial():
    # Classic dimensionless figure-eight orbit initial conditions.
    p=np.array([[-.97000436,.24308753],[.97000436,-.24308753],[0.,0.]])
    v=np.array([[.466203685,.43236573],[.466203685,.43236573],[-.93240737,-.86473146]])
    return p,v

def simulate(frames,dt=.002):
    p,v=initial()
    for _ in range(frames):
        for _ in range(12):
            a=acceleration(p); p+=dt*v+.5*dt**2*a
            v+=.5*dt*(a+acceleration(p))
        yield p.copy(),v.copy()
