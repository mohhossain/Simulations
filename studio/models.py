"""Stochastic models. Same seed reproduces each result; all parameters are explicit."""
import numpy as np


def checkout(seed, n=180):
    """Compare random choice of 3 separate lines vs one line, same customers/service."""
    rng = np.random.default_rng(seed)
    arrivals = np.cumsum(rng.exponential(0.48, n))
    service = rng.uniform(0.8, 2.0, n)
    choices = rng.integers(0, 3, n)
    def policy(shared):
        free = np.zeros(3); starts = np.empty(n); servers = np.empty(n, dtype=int)
        for i, a in enumerate(arrivals):
            k = int(np.argmin(free)) if shared else choices[i]
            servers[i] = k; starts[i] = max(a, free[k]); free[k] = starts[i] + service[i]
        return starts, servers
    a, ka = policy(False); b, kb = policy(True)
    return {'arrivals': arrivals, 'service': service, 'separate': a, 'shared': b,
            'separate_servers':ka, 'shared_servers':kb, 'n':n,
            'separate_wait':a-arrivals, 'shared_wait':b-arrivals}


def birthdays(seed, trials=1500, people=23):
    """Equal-probability calendar days, independent draws, ignoring leap days."""
    rng = np.random.default_rng(seed)
    groups = rng.integers(0, 365, (trials, people))
    collisions = (np.diff(np.sort(groups, axis=1), axis=1) == 0).any(axis=1)
    return {'groups': groups, 'collisions': collisions, 'n': trials, 'people':people}


def pi_points(seed, n=1_000_000):
    rng = np.random.default_rng(seed)
    pts = rng.uniform(-1,1,(n,2)); inside = (pts**2).sum(axis=1)<=1
    return {'points':pts,'inside':inside,'cumulative':np.cumsum(inside, dtype=np.int64),'n':n}
