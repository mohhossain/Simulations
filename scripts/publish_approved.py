"""Trusted-main, exact independent-QA-bound Vortheory release; never runs on PR/push."""
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
from zoneinfo import ZoneInfo

from buffer_draft_test import EXPECTED, channels, upload
from verify_buffer import graphql

ROOT = Path(".")
REPO = "mohhossain/Simulations"
SERVICES = set(EXPECTED)
SHA = re.compile(r"^[0-9a-f]{64}$")
COMMIT = re.compile(r"^[0-9a-f]{40}$")
SLUG = re.compile(r"^[a-z0-9][a-z0-9_-]{2,79}$")
BASENAME = re.compile(r"^[a-zA-Z0-9_-]+\.mp4$")
ARTNAME = re.compile(r"^[a-zA-Z0-9_-]+$")
JOURNAL = Path("ops/publishing/journal")
ENABLE = Path("ops/publishing/normal-enabled.json")
BOUND = ("asset_sha256", "source_commit", "run_id", "artifact_id", "artifact_name",
         "file_name", "seed", "experiment_id", "title", "caption")

def need(ok, label):
    if not ok:
        raise RuntimeError(label)

def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def date_et():
    return dt.datetime.now(ZoneInfo("America/New_York")).date().isoformat()

def read(path):
    return json.loads(path.read_text())

def rootpath(path):
    return ROOT / path

def check_env():
    need(os.getenv("GITHUB_REPOSITORY") == REPO and
         os.getenv("GITHUB_REF") == "refs/heads/main", "Untrusted release context")
    need(os.getenv("GITHUB_EVENT_NAME") in {"schedule","workflow_dispatch"},
         "Not a dedicated release execution")

def validate(path, today):
    record = read(path)
    a = record.get("asset_sha256", "")
    need(isinstance(a, str) and SHA.fullmatch(a), "Bad asset SHA")
    need(path == rootpath(Path("ops/releases")/today/(a+".json")), "Untrusted release path")
    need(record.get("date") == today and record.get("approved") is True, "Wrong date or approval missing")
    need(record.get("mode") in {"trial","normal"}, "Wrong release mode")
    need(record.get("destinations") == EXPECTED, "Destination identity mismatch")
    need(isinstance(record.get("source_commit"), str) and COMMIT.fullmatch(record["source_commit"]), "Bad source commit")
    for field in ("run_id","artifact_id","seed"):
        need(type(record.get(field)) is int and record[field]>=0, "Bad provenance integer")
    need(record["run_id"]>0 and record["artifact_id"]>0, "Incomplete provenance")
    need(isinstance(record.get("artifact_name"),str) and ARTNAME.fullmatch(record["artifact_name"]), "Bad artifact name")
    need(isinstance(record.get("file_name"),str) and BASENAME.fullmatch(record["file_name"]), "Bad media filename")
    need(isinstance(record.get("experiment_id"),str) and SLUG.fullmatch(record["experiment_id"]), "Bad experiment ID")
    for field,limit in (("title",100),("caption",2000)):
        need(isinstance(record.get(field),str) and 1<=len(record[field].strip())<=limit, "Bad approved text")
    # Independent QA evidence is a separate immutable per-asset record, never producer-created.
    qpath=rootpath(Path("ops/qa/assets")/(a+".json"))
    need(qpath.is_file() and record.get("qa_record")==str(Path("ops/qa/assets")/(a+".json")), "Independent QA file missing")
    need(record.get("qa_record_sha256")==sha256(qpath), "QA record checksum mismatch")
    q=read(qpath)
    need(q.get("reviewer_role")=="independent-qa" and q.get("status")=="PASS", "Independent PASS missing")
    need(all(q.get(key)==record.get(key) for key in BOUND), "QA and release provenance mismatch")
    need(all(isinstance(q.get(field),str) and len(q[field].strip())>=12 for field in
        ("scientific_evidence","video_evidence","audio_evidence","rights_evidence")), "QA evidence incomplete")
    return record

def journals():
    folder=rootpath(JOURNAL)
    return [read(p) for p in sorted(folder.glob("*.json"))]

def sent_all(j):
    c=j.get("channels",{})
    return set(c)==SERVICES and all(p.get("status")=="sent" and p.get("id") and p.get("externalLink") for p in c.values())

def gate(record, records, today):
    need(record["date"]==today, "Wrong local day")
    need(not any(j.get("asset_sha256")==record["asset_sha256"] or
                 j.get("experiment_id")==record["experiment_id"] for j in records), "Asset or experiment already attempted")
    need(not any(j.get("state")!="all_sent" for j in records), "An earlier attempt needs reconciliation")
    need(sum(j.get("date")==today for j in records)<3, "Daily original cap reached")
    trials=[j for j in records if j.get("mode")=="trial"]
    if record["mode"]=="trial":
        need(not trials, "First public trial already attempted")
    else:
        need(len(trials)==1 and sent_all(trials[0]) and trials[0]["state"]=="all_sent", "First trial not verified")
        flag=rootpath(ENABLE)
        need(flag.is_file(), "Normal release not enabled after verified first trial")
        f=read(flag)
        need(f.get("PUBLISH_ENABLED") is True and f.get("first_trial_sha256")==trials[0]["asset_sha256"], "Normal release flag invalid")

def api(path):
    return json.loads(subprocess.check_output(["gh","api",path], stderr=subprocess.DEVNULL))

def verify_artifact(a):
    run=api(f"repos/{REPO}/actions/runs/{a['run_id']}")
    need(run.get("head_sha")==a["source_commit"] and run.get("conclusion")=="success" and
         run.get("status")=="completed", "Run is not exact successful source run")
    r=api(f"repos/{REPO}/actions/artifacts/{a['artifact_id']}")
    need(r.get("id")==a["artifact_id"] and r.get("name")==a["artifact_name"] and not r.get("expired") and
         r.get("workflow_run",{}).get("id")==a["run_id"], "Artifact does not belong to exact run")

def attest(a, folder):
    p=folder/a["file_name"]
    need(p.is_file() and sha256(p)==a["asset_sha256"], "MP4 hash mismatch")
    m=read(folder/"manifest.json")
    need(m.get("seed")==a["seed"] and m.get("asset_sha256",m.get("sha256"))==a["asset_sha256"], "Artifact manifest mismatch")
    probe=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_entries",
          "stream=codec_name,width,height,r_frame_rate:format=duration","-of","json",str(p)]))
    v=[s for s in probe["streams"] if s["codec_name"]=="h264"]
    au=[s for s in probe["streams"] if s["codec_name"]=="aac"]
    need(len(v)==1 and len(au)==1 and (v[0]["width"],v[0]["height"],v[0]["r_frame_rate"])==(1080,1920,"30/1")
         and 18<=float(probe["format"]["duration"])<=25,"Invalid video profile")
    return p

def write_journal(j):
    p=rootpath(JOURNAL/(j["asset_sha256"]+".json"))
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(j,indent=2)+"\n")
    subprocess.run(["git","add",str(p)],check=True)
    subprocess.run(["git","-c","user.name=Vortheory Publisher","-c","user.email=actions@users.noreply.github.com",
                    "commit","-m","Record verified Vortheory release attempt"],check=True)
    # Non-force push is the durable CAS; if it fails, STOP, keeping earlier attempt journal.
    subprocess.run(["git","push","origin","HEAD:main"],check=True)

def reconcile_one(key,j):
    before=json.dumps(j,sort_keys=True)
    for svc,p in list(j["channels"].items()):
        if p.get("id") and not (p.get("status")=="sent" and p.get("externalLink")):
            j["channels"][svc]=graphql(key,"query One($id:PostId!){post(input:{id:$id}){id status externalLink}}",
                                      {"id":p["id"]})["post"]
    j["state"]="all_sent" if sent_all(j) else "verification_pending_or_failed"
    if json.dumps(j,sort_keys=True)!=before:write_journal(j)
    return j["state"]=="all_sent"

def pending_reconcile():
    rows=[j for j in journals() if j.get("state")!="all_sent"]
    if not rows:return
    key=os.environ["BUFFER_API_KEY"]
    for j in rows:
        # No new mutation in reconciliation. Missing IDs must be investigated, never re-created.
        need(reconcile_one(key,j),"Earlier attempt unresolved: check per-channel IDs; no automatic retry")

def prepare():
    check_env()
    today=date_et()
    # Journal reconciliation is a separate secret-bearing step before prepare/publish.
    for path in sorted(rootpath(Path("ops/releases")/today).glob("*.json")):
        try:
            a=validate(path,today);gate(a,journals(),today);verify_artifact(a)
        except (RuntimeError,KeyError,ValueError,TypeError,OSError,subprocess.SubprocessError):
            continue
        with open(os.environ["GITHUB_OUTPUT"],"a") as out:
            out.write(f"ready=true\nasset_sha256={a['asset_sha256']}\nrun_id={a['run_id']}\nartifact_name={a['artifact_name']}\n")
        return
    with open(os.environ["GITHUB_OUTPUT"],"a") as out:
        out.write("ready=false\n")
    print("No unconsumed eligible release record.")

def create_post(key,c,asset,a):
    svc=c["service"]
    metadata={"instagram":{"type":"reel","shouldShareToFeed":True},
              "youtube":{"type":"short","title":a["title"],"categoryId":"28","privacy":"public",
                         "madeForKids":False,"notifySubscribers":False},"tiktok":{}}
    i={"channelId":c["id"],"text":a["caption"],"mode":"shareNow","schedulingType":"automatic",
       "saveToDraft":False,"needsApproval":False,"aiAssisted":True,"assets":[{"video":{"id":asset}}],
       "metadata":{svc:metadata[svc]}}
    r=graphql(key,"mutation Release($input:CreatePostInput!){createPost(input:$input){__typename ... on PostActionSuccess{post{id status externalLink}}}}",{"input":i})["createPost"]
    need(r.get("__typename")=="PostActionSuccess" and r.get("post",{}).get("id"),
         "Post result not confirmed; reconcile before any further write")
    return r["post"]

def publish(asset_sha, folder):
    check_env();need(SHA.fullmatch(asset_sha),"Bad selection SHA")
    today=date_et();a=validate(rootpath(Path("ops/releases")/today/(asset_sha+".json")),today)
    gate(a,journals(),today);verify_artifact(a);video=attest(a,Path(folder))
    key=os.environ["BUFFER_API_KEY"];org,target=channels(key)
    for c in target:
        # Existing three verified channels only; no full queues or unverified account.
        query="query { posts(first:11,input:{organizationId:"+json.dumps(org)+",filter:{status:[scheduled],channelIds:["+json.dumps(c["id"])+"]}}){edges{node{id}} pageInfo{hasNextPage}} }"
        page=graphql(key,query)["posts"]
        need(len(page["edges"])<10 and not page["pageInfo"]["hasNextPage"],"Channel queue full")
    j={"date":today,"mode":a["mode"],"experiment_id":a["experiment_id"],"asset_sha256":a["asset_sha256"],
       "source_commit":a["source_commit"],"run_id":a["run_id"],"artifact_id":a["artifact_id"],
       "seed":a["seed"],"state":"attempt_started","channels":{}}
    write_journal(j)  # Durable before any upload or post mutation.
    asset=upload(key,org,video)
    for c in sorted(target,key=lambda c:c["service"]):
        j["channels"][c["service"]]={"status":"attempting"}
        write_journal(j) # durable before individual public mutation
        j["channels"][c["service"]]=create_post(key,c,asset,a)
        write_journal(j)
    for _ in range(8):
        if reconcile_one(key,j):return
        time.sleep(20)
    need(False,"Sent state unconfirmed, reconcile existing IDs before any new publication")

if __name__=="__main__":
    try:
        cmd=sys.argv[1]
        if cmd=="reconcile":check_env();pending_reconcile()
        elif cmd=="prepare":prepare()
        elif cmd=="publish":publish(sys.argv[2],sys.argv[3])
        else:need(False,"Unknown command")
    except (RuntimeError,KeyError,ValueError,TypeError,IndexError,OSError,subprocess.SubprocessError):
        sys.exit("Vortheory release safety gate/API stopped; reconcile durable journal before retry.")
