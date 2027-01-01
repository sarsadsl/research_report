"""Read-only existing private Queue ledger adapter for EPC formal authorization.
Never reads inbound metadata as approval, never modifies queue or reservations.
Production caller must already hold ordinary exclusive worker lock.
"""
import json,sqlite3
from contextlib import closing
from pathlib import Path
from .epc_review_plan import require
from .epc_formal_approval import ishash

def read_epc_job_approval_payload(state_root,*,job_id,target,run_id,task_hash,task_identity,release_base_commit,verifier_code_hash):
    root=Path(state_root);require(root.is_absolute() and root.resolve()==root and root.is_dir(),"EPC_JOB_STATE_ROOT")
    path=root/"queue.sqlite3";require(path.resolve()==path and path.is_file(),"EPC_JOB_LEDGER_PATH")
    require(ishash(job_id) and ishash(task_hash) and ishash(verifier_code_hash) and isinstance(release_base_commit,str) and len(release_base_commit)==40,"EPC_JOB_REQUEST_IDENTITY")
    with closing(sqlite3.connect(path.as_uri()+"?mode=ro",uri=True)) as db:
        db.row_factory=sqlite3.Row
        jobs=db.execute("SELECT id,target,status,result FROM jobs WHERE id=? AND target=?",(job_id,target)).fetchall()
        identities=db.execute("SELECT run_id,identity,hash,target,job,completed FROM identities WHERE job=? AND run_id=? AND target=?",(job_id,run_id,target)).fetchall()
        require(len(jobs)==len(identities)==1,"EPC_JOB_LEDGER_UNIQUE_RESERVATION")
        job,identity=jobs[0],identities[0]
        require(job["status"] in ("epc-controller-pending",) and identity["completed"]==0 and identity["identity"]==task_identity and identity["hash"]==task_hash,"EPC_JOB_LEDGER_RESERVATION_INACTIVE")
        result=json.loads(job["result"] or "{}");a=result.get("epcFormalApproval")
        require(isinstance(a,dict) and a.get("jobId")==job_id and a.get("target")==target and a.get("runId")==run_id and a.get("taskIdentity")==task_identity and a.get("taskHash")==task_hash and a.get("releaseBaseCommit")==release_base_commit and a.get("verifierCodeHash")==verifier_code_hash,"EPC_JOB_LEDGER_AUTHORIZATION_IDENTITY")
        fields={"packageHash","reportHash","reviewContextHash","verifierCodeHash","approvedPlanHash","extractorCodeManifestHash","approvalFileSha256","dispatchManifestSha256"}
        require(all(ishash(a.get(k)) for k in fields) and isinstance(a.get("slug"),str) and a.get("approvalMode")=="FORMAL_INDEPENDENT_REVIEW_AUTHORIZED","EPC_JOB_LEDGER_AUTHORIZATION_HASH_FIELDS")
        if "readerProfileHash" in a:
            require(ishash(a.get("readerProfileHash")),"EPC_JOB_LEDGER_READER_PROFILE_HASH")
            fields.add("readerProfileHash")
        return {k:a[k] for k in fields|{"jobId","slug"}}

class FormalEpcJobAuthorization(dict):
    """Private trusted in-process ledger capability, not inbound task JSON."""
    pass

def load_epc_job_approval(state_root,**expected):
    from .epc_controller import EPC_FORMAL_RELEASE_ENABLED
    require(EPC_FORMAL_RELEASE_ENABLED is True,"EPC_JOB_LEDGER_FEATURE_OFF")
    return FormalEpcJobAuthorization(read_epc_job_approval_payload(state_root,**expected))


class FormalEpcContextPreparation(dict):
    """Distinct private capability: deterministic context preparation only; no review/sign."""
    pass

def load_epc_context_preparation(state_root,*,job_id,target,run_id,task_hash,task_identity,release_base_commit,verifier_code_hash):
    from .epc_controller import EPC_FORMAL_RELEASE_ENABLED
    require(EPC_FORMAL_RELEASE_ENABLED is True,"EPC_CONTEXT_LEDGER_FEATURE_OFF")
    root=Path(state_root);path=root/"queue.sqlite3"
    require(root.is_absolute() and root.resolve()==root and path.is_file() and path.resolve()==path,"EPC_CONTEXT_LEDGER_PATH")
    with closing(sqlite3.connect(path.as_uri()+"?mode=ro",uri=True)) as db:
        db.row_factory=sqlite3.Row
        jobs=db.execute("SELECT status,result FROM jobs WHERE id=? AND target=?",(job_id,target)).fetchall();links=db.execute("SELECT completed,hash,identity FROM identities WHERE job=? AND run_id=? AND target=?",(job_id,run_id,target)).fetchall()
        require(len(jobs)==len(links)==1 and jobs[0]["status"] in ("epc-controller-pending",) and links[0]["completed"]==0 and links[0]["hash"]==task_hash and links[0]["identity"]==task_identity,"EPC_CONTEXT_LEDGER_RESERVATION")
        a=json.loads(jobs[0]["result"] or "{}").get("epcContextPreparation")
        expected=dict(jobId=job_id,target=target,runId=run_id,taskHash=task_hash,taskIdentity=task_identity,releaseBaseCommit=release_base_commit,verifierCodeHash=verifier_code_hash)
        require(isinstance(a,dict) and a.get("mode")=="FORMAL_CONTEXT_PREPARATION_ONLY" and all(a.get(k)==v for k,v in expected.items()) and all(ishash(a.get(k)) for k in ("packageHash","reportHash","readerProfileHash","renderQcSha256")) and isinstance(a.get("slug"),str),"EPC_CONTEXT_LEDGER_AUTHORIZATION")
        return FormalEpcContextPreparation(a)
