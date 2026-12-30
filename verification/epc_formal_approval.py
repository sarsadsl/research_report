"""Versioned trusted-controller authorization predicate.
A private task/package cannot authorize itself. Production remains disabled;
an independently authenticated job ledger must provide expected hashes.
"""
import json
from pathlib import Path
from .epc_review_plan import require,canonical,sha
from .hashing import sha256_canonical

class FormalEpcControllerApproval(dict):
    """In-process local controller capability; never deserialized from task."""
    def __init__(self,record,*,record_hash,trusted_root,expected_job_id):
        super().__init__(record);self.record_hash=record_hash;self.trusted_root=trusted_root;self.expected_job_id=expected_job_id

_REQUIRED={"schemaVersion","mode","jobId","slug","packageHash","reportHash","reviewContextHash","verifierCodeHash","approvedPlanHash","extractorCodeManifestHash","extractorCodeFiles"}
_HASHES={"packageHash","reportHash","reviewContextHash","verifierCodeHash","approvedPlanHash","extractorCodeManifestHash"}
def ishash(v):return isinstance(v,str) and len(v)==64 and all(c in "0123456789abcdef" for c in v)

def verify_formal_approval_record(record,*,trusted_expected,context,trusted_worker_root,required_closure_paths):
    reader=context.get("fullReport",{}).get("readerProfileHash");required=_REQUIRED|({"readerProfileHash"} if reader else set());hashes=_HASHES|({"readerProfileHash"} if reader else set())
    require(type(record) is dict and set(record)==required and record.get("schemaVersion")=="1.1.0" and record.get("mode")=="FORMAL_INDEPENDENT_REVIEW_AUTHORIZED","EPC_FORMAL_APPROVAL_SCHEMA")
    require(all(ishash(record[k]) for k in hashes),"EPC_FORMAL_APPROVAL_HASH")
    package=context["package"];report=context["fullReport"]
    require(package["schemaVersion"]=="1.1.0" and package["report"]["status"]=="published" and package["report"]["visibility"]=="listed","EPC_FORMAL_APPROVAL_PUBLISHED_CANDIDATE")
    artifact=context.get("formalArtifactHashes",{});
    if reader: require(record["readerProfileHash"]==reader==artifact.get("readerProfileHash") and ishash(report.get("readerScopeHash")),"EPC_FORMAL_READER_SCOPE_PIN")
    require(artifact.get("packageHash")==record["packageHash"] and artifact.get("reportHash")==record["reportHash"] and artifact.get("verifierCodeHash")==record["verifierCodeHash"],"EPC_FORMAL_APPROVAL_VERIFIED_ARTIFACT_PIN")
    require(record["slug"]==package["company"]["slug"] and record["packageHash"]==sha256_canonical(package) and record["reportHash"]==report["sha256"] and record["reviewContextHash"]==sha256_canonical(context),"EPC_FORMAL_APPROVAL_CURRENT_CONTEXT")
    require(isinstance(trusted_expected,dict) and all(record[k]==trusted_expected.get(k) for k in hashes|{"slug","jobId"}) and bool(record["jobId"]),"EPC_FORMAL_APPROVAL_TRUSTED_LEDGER_BINDING")
    code=record["extractorCodeFiles"];root=Path(trusted_worker_root)
    require(root.is_absolute() and root.resolve()==root and root.is_dir() and isinstance(code,dict) and len(code)>=2 and set(code)==set(required_closure_paths),"EPC_FORMAL_APPROVAL_EXACT_CLOSURE")
    require(sha(canonical(code))==record["extractorCodeManifestHash"] and all(ishash(v) for v in code.values()),"EPC_FORMAL_APPROVAL_CLOSURE_HASH")
    for name,digest in code.items():
        p=Path(name);require(p.is_absolute() and p.resolve()==p and p.is_relative_to(root) and p.is_file() and sha(p.read_bytes())==digest,"EPC_FORMAL_APPROVAL_CODE_SOURCE")
    return True

def load_formal_controller_approval(private_root,*,trusted_expected,context,trusted_worker_root,required_closure_paths):
    from .epc_controller import EPC_FORMAL_RELEASE_ENABLED
    require(EPC_FORMAL_RELEASE_ENABLED is True,"EPC_FORMAL_APPROVAL_FEATURE_OFF")
    root=Path(private_root);require(root.is_absolute() and root.resolve()==root and root.is_dir(),"EPC_FORMAL_APPROVAL_PRIVATE_ROOT")
    path=root/"epc-formal-controller-approval.json";require(path.resolve()==path and path.is_file(),"EPC_FORMAL_APPROVAL_FILE")
    raw=path.read_bytes();digest=sha(raw)
    require(ishash(trusted_expected.get("approvalFileSha256")) and digest==trusted_expected["approvalFileSha256"],"EPC_FORMAL_APPROVAL_FILE_HASH")
    record=json.loads(raw)
    require(verify_formal_approval_record(record,trusted_expected=trusted_expected,context=context,trusted_worker_root=trusted_worker_root,required_closure_paths=required_closure_paths),"EPC_FORMAL_APPROVAL_REPLAY")
    return FormalEpcControllerApproval(record,record_hash=digest,trusted_root=root,expected_job_id=trusted_expected["jobId"])
