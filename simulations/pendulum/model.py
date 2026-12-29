"""Equal-mass, equal-length, frictionless double pendulums (g=l=m=1)."""
import numpy as np

def derivative(y):
    a,b,u,v = y.T
    d=a-b
    den=3-np.cos(2*d)
    du=(-3*np.sin(a)-np.sin(a-2*b)-2*np.sin(d)*(v*v+u*u*np.cos(d)))/den
    dv=2*np.sin(d)*(2*u*u+2*np.cos(a)+v*v*np.cos(d))/den
    return np.stack([u,v,du,dv],axis=-1)

def simulate(frames,n=1000,dt=0.01):
    y=np.zeros((n,4)); y[:,0]=2.05+np.linspace(0,np.deg2rad(.001),n); y[:,1]=1.15
    for _ in range(frames):
        for _ in range(6):
            k1=derivative(y); k2=derivative(y+dt*k1/2); k3=derivative(y+dt*k2/2); k4=derivative(y+dt*k3)
            y+=dt*(k1+2*k2+2*k3+k4)/6
        yield y.copy()

def endpoints(y):
    a,b=y[:,0],y[:,1]
    p=np.stack([np.sin(a),np.cos(a)],axis=-1)
    q=p+np.stack([np.sin(b),np.cos(b)],axis=-1)
    return p,q
