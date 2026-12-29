"""Uniform independent points in [-1,1]^2; pi estimate = 4 * in_circle / n."""
import numpy as np

def run(n=1_000_000,seed=2026):
    points=np.random.default_rng(seed).uniform(-1,1,(n,2))
    inside=np.sum(points**2,axis=1)<=1
    cumulative=np.cumsum(inside,dtype=np.int64)
    return points,inside,cumulative
