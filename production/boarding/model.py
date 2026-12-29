"""Discrete assigned-seat single-aisle model, preregistered before results."""
import random, statistics
SEED=2154655669
ROWS=12
SEATS_PER_ROW=4
N=ROWS*SEATS_PER_ROW
TRIALS=100
VERSION="boarding-ca-v1"
# In each row: 0 left window, 1 left aisle, 2 right aisle, 3 right window.
def row(pid): return pid//SEATS_PER_ROW
def seat(pid): return pid%SEATS_PER_ROW
def attributes(trial_seed):
    rng=random.Random(trial_seed)
    stow=[rng.randint(3,10) for _ in range(N)]
    penalty=[rng.randint(2,4) for _ in range(N)]
    priority=list(range(N))
    rng.shuffle(priority)
    back=sorted(priority,key=lambda pid: -(row(pid)//4))
    return stow,penalty,priority,back
def duration(pid,stow,penalty,seated):
    s=seat(pid)
    aisle=pid+1 if s==0 else pid-1 if s==3 else None
    return stow[pid]+(penalty[pid] if aisle is not None and aisle in seated else 0)
def state(aisle,remaining,seated,queue):
    return {"aisle":list(aisle),"remaining":list(remaining),"seated":sorted(seated),"queue":list(queue)}
def run(order, stow, penalty, trace=False):
    if sorted(order)!=list(range(N)): raise ValueError("Each passenger must appear exactly once")
    aisle=[None]*ROWS
    remaining=[0]*ROWS
    seated=set()
    queue=list(order)
    snapshots=[state(aisle,remaining,seated,queue)] if trace else []
    t=0
    while len(seated)<N:
        prev=aisle[:]; prev_remaining=remaining[:]; already=set(seated)
        nxt=aisle[:]; rem=remaining[:]
        # All decisions depend on prior step; a cell cannot be entered if initially occupied.
        for i,pid in enumerate(prev):
            if pid is None: continue
            target=row(pid)
            if i==target:
                assert prev_remaining[i]>0
                rem[i]=prev_remaining[i]-1
                if rem[i]==0:
                    nxt[i]=None
                    assert pid not in seated
                    seated.add(pid)
            elif i<target and prev[i+1] is None:
                nxt[i]=None
                rem[i]=0
                assert nxt[i+1] is None
                nxt[i+1]=pid
                rem[i+1]=duration(pid,stow,penalty,already) if i+1==target else 0
            elif i>target:
                raise AssertionError("Passed assigned row")
        if queue and prev[0] is None:
            pid=queue.pop(0)
            assert nxt[0] is None
            nxt[0]=pid
            rem[0]=duration(pid,stow,penalty,already) if row(pid)==0 else 0
        aisle,remaining=nxt,rem; t+=1
        active=[p for p in aisle if p is not None]
        assert len(active)==len(set(active))
        assert len(active)+len(queue)+len(seated)==N
        assert len(set(active)|set(queue)|seated)==N
        assert all(p is None or i<=row(p) for i,p in enumerate(aisle))
        assert all((p is not None and i==row(p))==(remaining[i]>0) for i,p in enumerate(aisle))
        if trace: snapshots.append(state(aisle,remaining,seated,queue))
        if t>5000:raise RuntimeError("Boarding did not finish")
    return t,snapshots
def experiment(seed=SEED,trials=TRIALS):
    rng=random.Random(seed)
    results=[]
    for i in range(trials):
        sub=rng.getrandbits(64)
        stow,penalty,random_order,back_order=attributes(sub)
        random_t,_=run(random_order,stow,penalty)
        back_t,_=run(back_order,stow,penalty)
        results.append({"trial":i,"trial_seed":sub,"random_seconds":random_t,"back_seconds":back_t,"back_minus_random":back_t-random_t})
    delta=[r["back_minus_random"] for r in results]
    return {"experiment_id":"boarding-ca","model_version":VERSION,"seed":seed,
        "trials":trials,"parameters":{"rows":ROWS,"seats_per_row":SEATS_PER_ROW,"passengers":N,"stow_uniform_int_seconds":[3,10],
        "window_seat_interference_uniform_int_seconds":[2,4],"rear_first_blocks":3,"one_cell_per_second":1,
        "input_matching":"same stow, penalty, seats, priority permutation within block"},
        "primary_outcome":"elapsed modeled seconds until all seated",
        "results":results,"random_mean":statistics.mean(r["random_seconds"] for r in results),
        "back_mean":statistics.mean(r["back_seconds"] for r in results),
        "mean_back_minus_random":statistics.mean(delta),"min_delta":min(delta),"max_delta":max(delta),
        "back_faster":sum(d<0 for d in delta),"random_faster":sum(d>0 for d in delta),"ties":sum(d==0 for d in delta),
        "replay_trial_index":0,"sources":["https://arxiv.org/abs/0802.0733","https://arxiv.org/abs/1108.5211"],
        "limitations":"Illustrative 48-seat discrete single-aisle cabin, assigned seats, no priority groups, families, accessibility or calibrated real-aircraft predictions."}
if __name__=="__main__":
    import json
    print(json.dumps(experiment(),indent=2))
