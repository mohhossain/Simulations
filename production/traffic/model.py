"""Paired stochastic cellular-automaton traffic experiment, not a road forecast."""
import random, json, statistics
VERSION = "ring-ca-v1"
SEED = 2435607546
CELLS, CARS, STEPS, TRIALS, VMAX, BRAKE_P = 120, 24, 150, 100, 5, .12
THRESHOLD = 1
def case(seed, perturb=False):
    rng=random.Random(seed)
    pos=list(range(0,CELLS,CELLS//CARS))
    vel=[3]*CARS
    hist=[]
    for t in range(STEPS):
        # Every driver consumes identical common random numbers in each arm.
        random_brakes=[rng.random()<BRAKE_P for _ in pos]
        gap=[(pos[(i+1)%CARS]-p-1)%CELLS for i,p in enumerate(pos)]
        nv=[max(0,min(v+1,VMAX,g)-(1 if random_brakes[i] else 0)) for i,(v,g) in enumerate(zip(vel,gap))]
        if perturb and 10<=t<13: nv[0]=0
        pos=[(p+v)%CELLS for p,v in zip(pos,nv)]
        vel=nv
        assert len(set(pos))==CARS and all(0<=v<=VMAX for v in vel)
        hist.append((pos[:],vel[:]))
    return hist
def slow_seconds(hist):
    return sum(v<=THRESHOLD for _,vs in hist for v in vs)
def experiment(seed=SEED):
    rng=random.Random(seed)
    rows=[]
    for i in range(TRIALS):
        s=rng.getrandbits(64)
        a,b=case(s),case(s,True)
        rows.append({"trial_seed":s,"control":slow_seconds(a),"slowdown":slow_seconds(b)})
    diffs=[r["slowdown"]-r["control"] for r in rows]
    return {"model":VERSION,"seed":seed,"trials":TRIALS,"parameters":{"cells":CELLS,"cars":CARS,"steps":STEPS,"vmax":VMAX,"random_brake_probability":BRAKE_P,"slow_threshold":THRESHOLD,"slowdown_steps":[10,11,12],"time_step_seconds":1},"control_mean":statistics.mean(r["control"] for r in rows),"slowdown_mean":statistics.mean(r["slowdown"] for r in rows),"mean_difference":statistics.mean(diffs),"difference_min":min(diffs),"difference_max":max(diffs),"increased_trials":sum(d>0 for d in diffs),"rows":rows,"replay_trial":0,"assumptions":"One-dimensional periodic cell model; one cell per car, simultaneous update, identical initial spacing and matched random draws; time steps are modeled seconds, not calibrated highway observations.","source":"https://doi.org/10.1088/1367-2630/10/3/033001"}
if __name__=="__main__": print(json.dumps(experiment(),indent=2))
