"""Same existing Queue reservation, distinct pre-render approval in job result."""
import json,sqlite3
from contextlib import closing
from pathlib import Path
from .epc_review_plan import require
from .epc_formal_approval import ishash
class FormalEpcRenderAuthorization(dict):pass
def load_epc_render_authorization(state_root,*,job_id,target,run_id,task_hash,task_identity,release_base_commit,verifier_code_hash,isolated_root):
 from .epc_controller import EPC_FORMAL_RELEASE_ENABLED
 require(EPC_FORMAL_RELEASE_ENABLED is True,"EPC_RENDER_LEDGER_FEATURE_OFF")
 root=Path(state_root);path=root/"queue.sqlite3";workspace=Path(isolated_root)
 require(root.is_absolute() and root.resolve()==root and path.is_file() and path.resolve()==path and workspace.is_absolute() and workspace.resolve()==workspace and workspace.is_relative_to(root/"jobs"/job_id),"EPC_RENDER_LEDGER_PRIVATE_WORKSPACE")
 with closing(sqlite3.connect(path.as_uri()+"?mode=ro",uri=True)) as db:
  db.row_factory=sqlite3.Row
  rows=db.execute("SELECT status,result FROM jobs WHERE id=? AND target=?",(job_id,target)).fetchall()
  links=db.execute("SELECT completed,hash,identity FROM identities WHERE job=? AND target=? AND run_id=?",(job_id,target,run_id)).fetchall()
  require(len(rows)==len(links)==1 and rows[0]["status"] in ("processing","publishing") and links[0]["completed"]==0 and links[0]["hash"]==task_hash and links[0]["identity"]==task_identity,"EPC_RENDER_LEDGER_RESERVATION")
  a=json.loads(rows[0]["result"] or "{}").get("epcRenderApproval")
  require(isinstance(a,dict) and a.get("mode")=="FORMAL_PRIVATE_CANDIDATE_RENDER" and a.get("jobId")==job_id and a.get("runId")==run_id and a.get("taskIdentity")==task_identity and a.get("taskHash")==task_hash and a.get("releaseBaseCommit")==release_base_commit and a.get("verifierCodeHash")==verifier_code_hash and a.get("isolatedRoot")==str(workspace) and ishash(a.get("packageHash")),"EPC_RENDER_LEDGER_TRUSTED_APPROVAL")
  return FormalEpcRenderAuthorization(a)
