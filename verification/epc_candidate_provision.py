"""Pure final candidate version provisioning and guarded private render bridge.
No actual published report is written or signed by this module in feature-off."""
import copy,re,json,subprocess
from datetime import datetime
from pathlib import Path
from .epc_review_plan import require
from .hashing import sha256_canonical
from .epc_schema_v11 import validate_package

def provision_formal_candidate(draft,manifest,profiles,issuance,*,strict_validator=validate_package):
    require(draft.get("schemaVersion")=="1.1.0" and draft["report"]["status"]=="draft" and draft["report"]["visibility"]=="unlisted","EPC_PROVISION_DRAFT_ONLY")
    require(issuance.get("draftPackageHash")==sha256_canonical(draft) and issuance.get("slug")==draft["company"]["slug"],"EPC_PROVISION_DRAFT_HASH")
    version=issuance.get("reportVersion");pkgversion=issuance.get("packageVersion")
    require(all(isinstance(v,str) and re.fullmatch(r"\d+\.\d+\.\d+",v) for v in (version,pkgversion)),"EPC_PROVISION_FINAL_VERSION")
    old=issuance.get("previousReportVersion")
    if old is not None:require(isinstance(old,str) and re.fullmatch(r"\d+\.\d+\.\d+",old) and tuple(map(int,version.split(".")))>tuple(map(int,old.split("."))),"EPC_PROVISION_VERSION_TRANSITION")
    stamp=issuance.get("publishedAt")
    require(isinstance(stamp,str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}",stamp) and datetime.fromisoformat(stamp).date().isoformat()>=draft["asOfDate"],"EPC_PROVISION_PUBLICATION_DATE")
    require(isinstance(issuance.get("expectedRenderedPages"),int) and issuance["expectedRenderedPages"]>0,"EPC_PROVISION_EXPECTED_PAGES")
    p=copy.deepcopy(draft);m=copy.deepcopy(manifest);r=copy.deepcopy(profiles)
    p["packageVersion"]=pkgversion;p["report"].update(id=issuance["reportId"],version=version,status="published",visibility="listed",publishedAt=stamp)
    require(p["report"]["id"]!=draft["report"]["id"] and p["report"]["id"]==issuance["reportId"],"EPC_PROVISION_REPORT_ID")
    m["reportVersion"]=version
    r["profiles"]["full-research"]["epcExpectedPages"]=issuance["expectedRenderedPages"]
    require(not strict_validator(p),"EPC_PROVISION_SCHEMA_DOMAIN")
    return {"package":p,"manifest":m,"profiles":r,"packageHash":sha256_canonical(p),"publicationAllowed":False,"independentReviewRequired":True}

def render_provisioned_private_candidate(root,slug,approval):
    from .epc_controller import EPC_FORMAL_RELEASE_ENABLED
    require(EPC_FORMAL_RELEASE_ENABLED is True,"EPC_PROVISION_FORMAL_FEATURE_OFF")
    # Approval must be a trusted job capability from pre-render ledger, not
    # an inbound candidate blob. The existing private worker supplies it.
    from .epc_render_ledger import FormalEpcRenderAuthorization
    require(isinstance(approval,FormalEpcRenderAuthorization),"EPC_PROVISION_PRIVATE_RENDER_AUTHORIZATION")
    base=Path(root).resolve()
    require(approval["isolatedRoot"]==str(base) and approval["slug"]==slug,"EPC_PROVISION_WORKSPACE_IDENTITY")
    result=subprocess.run(["node","scripts/epc-formal-render.mjs",slug],cwd=base,input=json.dumps(dict(approval)),text=True,encoding="utf-8",capture_output=True,timeout=120)
    require(result.returncode==0,"EPC_PROVISION_FORMAL_RENDER_FAILED")
    proof=json.loads(result.stdout);require(proof["status"]=="FORMAL_CANDIDATE_RENDERED_NOT_REVIEWED" and proof["packageHash"]==approval["packageHash"] and proof["publicationAllowed"] is False,"EPC_PROVISION_RENDER_PROOF")
    return proof

def promote_formal_candidate_to_review_path(root,slug,approval,proof):
    """Stage exact 4-QC bytes in a fresh isolated job worktree, not publish.
    Existing signed HTML is never overwritten by this route; caller must
    prepare a fresh private candidate slot, retaining prior signed archive.
    """
    from .epc_controller import EPC_FORMAL_RELEASE_ENABLED
    from .epc_render_ledger import FormalEpcRenderAuthorization
    from .epc_review_plan import sha
    require(EPC_FORMAL_RELEASE_ENABLED is True,"EPC_PROVISION_FORMAL_FEATURE_OFF")
    require(isinstance(approval,FormalEpcRenderAuthorization),"EPC_PROVISION_PRIVATE_RENDER_AUTHORIZATION")
    base=Path(root).resolve();require(approval["isolatedRoot"]==str(base) and approval["slug"]==slug,"EPC_PROVISION_WORKSPACE_IDENTITY")
    private=base/".research-verification"/slug;src=private/"epc-formal-candidate.html";qc_path=private/"epc-formal-candidate-qc.json"
    require(private.resolve()==private and src.resolve()==src and qc_path.resolve()==qc_path and src.is_file() and qc_path.is_file(),"EPC_PROVISION_PRIVATE_QC_FILES")
    raw=src.read_bytes();q=json.loads(qc_path.read_bytes());digest=sha(raw)
    require(q==proof and proof["packageHash"]==approval["packageHash"] and proof["reportHash"]==digest and proof["publicationAllowed"] is False and len(proof["qc"])==4 and {x["viewport"] for x in proof["qc"]}=={"desktop","laptop","mobile","offline"} and all(x["status"]=="PASS" and x["hash"]==digest for x in proof["qc"]),"EPC_PROVISION_EXACT_FOUR_DEVICE_QC")
    canonical_path=base/"research"/slug/"research-package.json";require(sha256_canonical(json.loads(canonical_path.read_bytes()))==proof["packageHash"],"EPC_PROVISION_CURRENT_CANONICAL_CHANGED")
    dest=base/"public"/"research"/"reports"/(slug+".html");require(dest.resolve()==dest and not dest.exists(),"EPC_PROVISION_REVIEW_SLOT_NOT_FRESH")
    dest.parent.mkdir(parents=True,exist_ok=True)
    require(dest.resolve()==dest,"EPC_PROVISION_REVIEW_PATH")
    with dest.open("xb") as f:f.write(raw)
    require(dest.read_bytes()==raw,"EPC_PROVISION_REVIEW_SLOT_HASH")
    return {"status":"FORMAL_CANDIDATE_READY_FOR_TRUSTED_CONTROLLER_APPROVAL","packageHash":proof["packageHash"],"reportHash":digest,"publicationAllowed":False}
