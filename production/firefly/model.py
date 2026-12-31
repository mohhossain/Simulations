"""Idealized phase oscillators, not a calibrated animal model."""
import random, statistics
import numpy as np
SEED=3937201151; N=48; TRIALS=100; DT=.05; STEPS=320; COUPLED_K=1.8
VERSION="firefly-inspired-phase-v1"
TAU=2*np.pi
def inputs(seed):
    rng=random.Random(seed)
    phase=np.asarray([rng.uniform(0,float(TAU)) for _ in range(N)],dtype=np.float64)
    omega=TAU*np.asarray([rng.uniform(.88,1.12) for _ in range(N)],dtype=np.float64)
    return phase,omega
def order(phase):
    return float(np.abs(np.exp(1j*phase).mean()))
def velocity(phase,omega,k):
    e=np.exp(1j*phase)
    return omega+k*np.imag(e.mean()*e.conjugate())
def simulate(phase,omega,k):
    phase=np.asarray(phase,dtype=np.float64).copy()
    omega=np.asarray(omega,dtype=np.float64)
    if phase.shape!=(N,) or omega.shape!=(N,):raise ValueError("Wrong population shape")
    states=np.empty((STEPS+1,N));agreement=np.empty(STEPS+1)
    states[0]=phase%TAU;agreement[0]=order(states[0])
    for i in range(STEPS):
        p=states[i]
        states[i+1]=(p+DT*velocity(p,omega,k))%TAU
        agreement[i+1]=order(states[i+1])
    assert np.isfinite(states).all() and np.isfinite(agreement).all()
    return states,agreement
def experiment(seed=SEED,trials=TRIALS):
    rng=random.Random(seed);rows=[]
    for i in range(trials):
        sub=rng.getrandbits(64)
        phase,omega=inputs(sub)
        _,no=simulate(phase,omega,0.);_,yes=simulate(phase,omega,COUPLED_K)
        na=float(np.mean(no[240:320]));ya=float(np.mean(yes[240:320]))
        rows.append({"trial":i,"trial_seed":sub,"uncoupled_R":na,"coupled_R":ya,"delta_R":ya-na})
    diff=[r["delta_R"] for r in rows]
    return {"experiment_id":"firefly-phase-sync","seed":seed,"model_version":VERSION,
      "trials":trials,"parameters":{"n":N,"dt":DT,"steps":STEPS,"phase_uniform_radians":[0,float(TAU)],
      "frequency_uniform_hz":[.88,1.12],"control_K_rad_s":0.,"coupled_K_rad_s":COUPLED_K,
      "metric_steps":[240,320],"metric_step_interval":"[240,320)","metric_time_seconds":"[12,16)"},
      "primary_metric":"Time mean of R=abs(mean(exp(i*theta))) across [12,16) s, averaged across trials",
      "results":rows,"uncoupled_mean_R":statistics.mean(r["uncoupled_R"] for r in rows),
      "coupled_mean_R":statistics.mean(r["coupled_R"] for r in rows),
      "mean_delta_R":statistics.mean(diff),"min_delta_R":min(diff),"max_delta_R":max(diff),
      "increased":sum(d>0 for d in diff),"decreased":sum(d<0 for d in diff),"ties":sum(d==0 for d in diff),
      "first_trial_index":0,
      "sources":["https://doi.org/10.1016/S0167-2789(00)00094-4","https://pubmed.ncbi.nlm.nih.gov/20616271/"],
      "limitations":"All-to-all coupled phase oscillators, fixed visual icons, idealized parameters; not a field study, empirical firefly mechanism or prediction."}
if __name__=="__main__":
    import json
    print(json.dumps(experiment(),indent=2))
