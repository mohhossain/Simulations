import unittest, tempfile, pathlib, json, hashlib
from unittest.mock import patch
import publish_approved as p
class GateTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.old=p.ROOT;p.ROOT=pathlib.Path(self.tmp.name)
        self.date="2026-12-29";self.sha="a"*64
        self.a={"date":self.date,"approved":True,"mode":"trial","asset_sha256":self.sha,
                "source_commit":"b"*40,"run_id":5,"artifact_id":6,"artifact_name":"traffic-production",
                "file_name":"traffic.mp4","seed":17,"experiment_id":"traffic-v2",
                "title":"Can traffic stop on its own?","caption":"Original model test",
                "destinations":p.EXPECTED,"qa_record":"ops/qa/assets/"+self.sha+".json"}
        self.q={k:self.a[k] for k in p.BOUND};self.q.update(status="PASS",reviewer_role="independent-qa")
        for k in ("scientific_evidence","video_evidence","audio_evidence","rights_evidence"):
            self.q[k]="Independent verified exact evidence"
        self.qpath=p.ROOT/self.a["qa_record"];self.qpath.parent.mkdir(parents=True);self.qpath.write_text(json.dumps(self.q))
        self.a["qa_record_sha256"]=p.sha256(self.qpath)
        self.path=p.ROOT/"ops/releases"/self.date/(self.sha+".json");self.path.parent.mkdir(parents=True);self.write()
    def tearDown(self):p.ROOT=self.old;self.tmp.cleanup()
    def write(self):self.path.write_text(json.dumps(self.a))
    def test_exact_valid(self):
        self.assertEqual(p.validate(self.path,self.date),self.a);p.gate(self.a,[],self.date)
    def test_missing_qa(self):
        self.qpath.unlink()
        with self.assertRaises(RuntimeError):p.validate(self.path,self.date)
    def test_changed_qa(self):
        self.qpath.write_text(json.dumps({**self.q,"status":"FAIL"}))
        with self.assertRaises(RuntimeError):p.validate(self.path,self.date)
    def test_not_independent(self):
        self.qpath.write_text(json.dumps({**self.q,"reviewer_role":"producer"}))
        self.a["qa_record_sha256"]=p.sha256(self.qpath);self.write()
        with self.assertRaises(RuntimeError):p.validate(self.path,self.date)
    def test_changed_caption(self):
        self.a["caption"]="swapped";self.write()
        with self.assertRaises(RuntimeError):p.validate(self.path,self.date)
    def test_wrong_channel(self):
        self.a["destinations"]={"instagram":"https://example.com"};self.write()
        with self.assertRaises(RuntimeError):p.validate(self.path,self.date)
    def test_stale(self):
        with self.assertRaises(RuntimeError):p.validate(self.path,"2026-12-30")
    def test_wrong_sha_before_upload(self):
        f=p.ROOT/"media";f.mkdir();(f/"traffic.mp4").write_bytes(b"wrong")
        with self.assertRaises(RuntimeError):p.attest(self.a,f)
    def test_replay(self):
        with self.assertRaises(RuntimeError):p.gate(self.a,[{"asset_sha256":self.sha,"state":"all_sent"}],self.date)
    def test_unresolved(self):
        with self.assertRaises(RuntimeError):p.gate(self.a,[{"asset_sha256":"c"*64,"state":"attempt_started"}],self.date)
    def test_normal_requires_trial(self):
        self.a["mode"]="normal"
        with self.assertRaises(RuntimeError):p.gate(self.a,[],self.date)
    def test_cap(self):
        trials=[{"asset_sha256":str(i)*64,"experiment_id":str(i),"state":"all_sent","date":self.date} for i in range(3)]
        with self.assertRaises(RuntimeError):p.gate(self.a,trials,self.date)
    def test_source_run_mismatch(self):
        with patch.object(p,"api",return_value={"head_sha":"c"*40,"status":"completed","conclusion":"success"}):
            with self.assertRaises(RuntimeError):p.verify_artifact(self.a)
    def test_sent_status(self):
        j={"channels":{s:{"id":s,"status":"scheduled","externalLink":None} for s in p.SERVICES}}
        self.assertFalse(p.sent_all(j))
        j["channels"]={s:{"id":s,"status":"sent","externalLink":"https://example.com/"+s} for s in p.SERVICES}
        self.assertTrue(p.sent_all(j))
    def test_normal_only_after_verified_trial_and_flag(self):
        self.a["mode"]="normal";j={"asset_sha256":"c"*64,"experiment_id":"old","mode":"trial","state":"all_sent",
            "date":self.date,"channels":{s:{"id":s,"status":"sent","externalLink":"https://example.com/"+s} for s in p.SERVICES}}
        with self.assertRaises(RuntimeError):p.gate(self.a,[j],self.date)
        flag=p.ROOT/p.ENABLE;flag.parent.mkdir(parents=True,exist_ok=True)
        flag.write_text(json.dumps({"PUBLISH_ENABLED":True,"first_trial_sha256":j["asset_sha256"]}))
        p.gate(self.a,[j],self.date)
if __name__=="__main__":unittest.main()
