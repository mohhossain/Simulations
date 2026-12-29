"""One-time Dec 29 Vortheory launch. Cannot be used as a general publisher."""
import hashlib,json,os,subprocess,sys,time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
from verify_buffer import graphql
from buffer_draft_test import channels, upload

DATE='2026-12-29'; APPROVAL=Path('ops/launch/2026-12-29.json'); JOURNAL=Path('ops/launch/2026-12-29-attempt.json')
ALLOWED={'checkout':('Which checkout line is actually faster?', 'Same randomized arrivals and service times, three staffed checkouts. We compare independently selected queues with a shared queue. A toy model, not a prediction. #Vortheory #Simulation #EverydayScience'), 'birthdays':('23 strangers. Same birthday?', 'We simulate 1,500 groups of 23 people, randomly drawing birthdays from 365 equally likely days. How often does a group contain a match? A probability model, not a survey. #Vortheory #Probability #Simulation')}

def read_approval():
    a=json.loads(APPROVAL.read_text())
    if a.get('approved') is not True or a.get('date')!=DATE or a.get('experiment') not in ALLOWED: raise RuntimeError('Missing or invalid first-launch QA approval')
    if not isinstance(a.get('run_id'),int) or a['run_id']!=52475997436: raise RuntimeError('Unapproved render run')
    if a.get('source_commit')!='8c466874f755b80796872a8e1f8f60abbb2ccb16': raise RuntimeError('Unapproved source commit')
    if not isinstance(a.get('seed'),int) or len(a.get('asset_sha256',''))!=64 or not a.get('qa_record'): raise RuntimeError('Incomplete QA provenance')
    q=Path(a['qa_record']);
    if q != Path('ops/qa/2026-12-29.md') or not q.is_file(): raise RuntimeError('Independent QA record not found')
    return a

def attest(a, folder):
    path=Path(folder)/f"{a['experiment']}.mp4"; m=json.loads(path.with_suffix('.json').read_text())
    if m.get('seed')!=a['seed'] or m.get('experiment')!=a['experiment'] or m.get('sha256')!=a['asset_sha256'] or hashlib.sha256(path.read_bytes()).hexdigest()!=a['asset_sha256']:raise RuntimeError('Asset / seed / manifest mismatch')
    probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_entries','stream=codec_name,width,height,r_frame_rate:format=duration','-of','json',str(path)]))
    video=[s for s in probe['streams'] if s['codec_name']=='h264'];audio=[s for s in probe['streams'] if s['codec_name']=='aac']
    if len(video)!=1 or len(audio)!=1 or (video[0]['width'],video[0]['height'],video[0]['r_frame_rate'])!=(1080,1920,'30/1') or not 18<=float(probe['format']['duration'])<=25:raise RuntimeError('Video profile mismatch')
    return path

def commit_journal(j):
    JOURNAL.parent.mkdir(parents=True,exist_ok=True);JOURNAL.write_text(json.dumps(j,indent=2)+'\n')
    subprocess.run(['git','add',str(JOURNAL)],check=True)
    subprocess.run(['git','-c','user.name=Vortheory Launch','-c','user.email=actions@users.noreply.github.com','commit','-m','Journal controlled first Vortheory release'],check=True)
    subprocess.run(['git','push','origin','HEAD:main'],check=True)

def create(key,c,asset,experiment):
    service=c['service'];title,caption=ALLOWED[experiment]
    metadata={'instagram':{'type':'reel','shouldShareToFeed':True},'youtube':{'type':'short','title':title,'categoryId':'28','privacy':'public','madeForKids':False,'notifySubscribers':False},'tiktok':{}}
    i={'channelId':c['id'],'text':caption,'mode':'shareNow','schedulingType':'automatic','saveToDraft':False,'needsApproval':False,'aiAssisted':True,'assets':[{'video':{'id':asset}}],'metadata':{service:metadata[service]}}
    res=graphql(key,'''mutation First($input:CreatePostInput!){createPost(input:$input){__typename ... on PostActionSuccess{post{id status externalLink}}}}''',{'input':i})['createPost']
    if res.get('__typename')!='PostActionSuccess':raise RuntimeError(service+' post creation failed or uncertain; reconcile before retry')
    return res['post']

def launch(a,folder):
    local=datetime.now(ZoneInfo('America/New_York'))
    if local.date().isoformat()!=DATE or not 18<=local.hour<=23:raise RuntimeError('Outside authorized evening launch window; do not publish')
    if os.getenv('GITHUB_REPOSITORY')!='mohhossain/Simulations' or os.getenv('GITHUB_REF')!='refs/heads/main':raise RuntimeError('Untrusted repository or ref')
    if JOURNAL.exists():raise RuntimeError('Launch already attempted; reconcile; no automatic retry')
    path=attest(a,folder);key=os.environ['BUFFER_API_KEY'];org,target=channels(key)
    for c in target:
        query='query { posts(first:11,input:{organizationId:'+json.dumps(org)+',filter:{status:[scheduled],channelIds:['+json.dumps(c['id'])+']}}){edges{node{id}} pageInfo{hasNextPage}} }'
        page=graphql(key,query)['posts']
        if len(page['edges'])>=10 or page['pageInfo']['hasNextPage']:raise RuntimeError('Queue full; no publication')
    j={'date':DATE,'experiment':a['experiment'],'seed':a['seed'],'asset_sha256':a['asset_sha256'],'source_commit':a['source_commit'],'state':'attempt_started','channels':{}}
    # Durable lock BEFORE any external write. An ambiguous outcome never auto-retries.
    commit_journal(j)
    asset=upload(key,org,path)
    for c in sorted(target,key=lambda x:x['service']):
        j['channels'][c['service']]={'status':'attempting'};commit_journal(j)
        res=create(key,c,asset,a['experiment']);j['channels'][c['service']]=res;commit_journal(j)
    for _ in range(8):
        for service,p in j['channels'].items():
            if p.get('status')=='sent' and p.get('externalLink'):continue
            j['channels'][service]=graphql(key,'query One($id:PostId!){post(input:{id:$id}){id status externalLink}}',{'id':p['id']})['post']
        if all(p.get('status')=='sent' and p.get('externalLink') for p in j['channels'].values()):break
        if any(p.get('status')=='error' for p in j['channels'].values()):break
        time.sleep(20)
    j['state']='all_sent' if all(p.get('status')=='sent' and p.get('externalLink') for p in j['channels'].values()) else 'verification_pending_or_failed'
    commit_journal(j);print(j['state'])
    if j['state']!='all_sent':raise RuntimeError('Not all platforms confirmed sent; reconcile journal, do not retry')

if __name__=='__main__':
    try:
        a=read_approval()
        if sys.argv[1]=='prepare':
            with open(os.environ['GITHUB_OUTPUT'],'a') as f:f.write(f"run_id={a['run_id']}\nexperiment={a['experiment']}\n")
        elif sys.argv[1]=='publish':launch(a,sys.argv[2])
        else:raise RuntimeError('Unknown launch mode')
    except (RuntimeError,ValueError,KeyError,IndexError,OSError,subprocess.SubprocessError):sys.exit('First launch safety gate or API failed; inspect QA/journal and reconcile before any retry.')
