import tempfile,sqlite3,json,unittest
from pathlib import Path
from .epc_job_ledger import read_epc_job_approval_payload,load_epc_job_approval

class EpcJobLedgerTests(unittest.TestCase):
 def test_existing_schema_readonly_exact_reservation(self):
  with tempfile.TemporaryDirectory() as tmp:
   state=Path(tmp).resolve();path=state/"queue.sqlite3"
   db=sqlite3.connect(path);self.addCleanup(db.close)
   db.executescript("CREATE TABLE jobs(id TEXT PRIMARY KEY,metadata TEXT NOT NULL,target TEXT NOT NULL,status TEXT NOT NULL,attempts INTEGER DEFAULT 0,next_at REAL DEFAULT 0,error TEXT,result TEXT,updated REAL NOT NULL);CREATE TABLE identities(run_id TEXT,identity TEXT,hash TEXT,target TEXT,job TEXT,completed INTEGER,UNIQUE(run_id,target),UNIQUE(identity,target));")
   kw=dict(job_id="a"*64,target="remote",run_id="synthetic-run",task_hash="b"*64,task_identity="task/synthetic",release_base_commit="c"*40,verifier_code_hash="d"*64)
   rec={"jobId":kw["job_id"],"target":"remote","runId":kw["run_id"],"taskHash":kw["task_hash"],"taskIdentity":kw["task_identity"],"releaseBaseCommit":kw["release_base_commit"],"verifierCodeHash":kw["verifier_code_hash"],"slug":"synthetic","approvalMode":"FORMAL_INDEPENDENT_REVIEW_AUTHORIZED",**{k:"e"*64 for k in ("packageHash","reportHash","reviewContextHash","approvedPlanHash","extractorCodeManifestHash","approvalFileSha256","dispatchManifestSha256")}}
   db.execute("INSERT INTO jobs(id,metadata,target,status,result,updated) VALUES(?,?,?,?,?,?)",(kw["job_id"],json.dumps({"epcFormalApproval":rec}),"remote","epc-controller-pending",json.dumps({"epcFormalApproval":rec}),1))
   db.execute("INSERT INTO identities VALUES(?,?,?,?,?,?)",(kw["run_id"],kw["task_identity"],kw["task_hash"],"remote",kw["job_id"],0));db.commit()
   before=path.read_bytes();out=read_epc_job_approval_payload(state,**kw);self.assertEqual(out["packageHash"],"e"*64);self.assertEqual(path.read_bytes(),before)
   for k,v in (("job_id","f"*64),("task_hash","f"*64),("task_identity","other"),("target","local"),("run_id","other"),("release_base_commit","f"*40),("verifier_code_hash","f"*64)):
    bad={**kw,k:v}
    with self.assertRaises(ValueError):read_epc_job_approval_payload(state,**bad)
   for legacy in ("processing","publishing"):
    db.execute("UPDATE jobs SET status=?",(legacy,));db.commit()
    with self.assertRaises(ValueError):read_epc_job_approval_payload(state,**kw)
   db.execute("UPDATE jobs SET status='published'");db.commit()
   with self.assertRaises(ValueError):read_epc_job_approval_payload(state,**kw)
   db.execute("UPDATE jobs SET status='epc-controller-pending',result=NULL");db.commit()
   with self.assertRaises(ValueError):read_epc_job_approval_payload(state,**kw)
   with self.assertRaisesRegex(ValueError,"FEATURE_OFF"):load_epc_job_approval(state,**kw)
   db.close()
