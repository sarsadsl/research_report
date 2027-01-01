"""Versioned actual formal context from authenticated private existing job.
No production use until existing worker approval/activation; no model in builder.
"""
import json,subprocess
from pathlib import Path
from .epc_review_plan import require
from .hashing import sha256_canonical
from .validator import validate_research_package
from .evidence import inspect_sources_and_evidence
from .cli import _build_source_evidence_for_gemini,_build_report_sections_context
from .generic_review_context import prepare_generic_citations
from .gemini_review import split_review_context_into_batches
from .epc_job_ledger import FormalEpcJobAuthorization,FormalEpcContextPreparation,load_epc_job_approval
from .epc_formal_approval import load_formal_controller_approval
from .epc_formal_record import run_formal_epc_review,revalidate_epc_formal_review

def _build_formal_context(slug,root,job,broker_root,*,preparation=False):
    from .epc_controller import EPC_FORMAL_RELEASE_ENABLED
    require(EPC_FORMAL_RELEASE_ENABLED is True,"EPC_FORMAL_CONTEXT_FEATURE_OFF")
    require(isinstance(job,FormalEpcContextPreparation if preparation else FormalEpcJobAuthorization) and job["slug"]==slug,"EPC_FORMAL_CONTEXT_PRIVATE_JOB")
    base=Path(root).resolve()
    p=base/"research"/slug/"research-package.json";html=base/"public"/"research"/"reports"/(slug+".html")
    require(p.is_file() and html.is_file() and p.resolve()==p and html.resolve()==html,"EPC_FORMAL_CONTEXT_CANDIDATE_FILES")
    package=json.loads(p.read_bytes())
    det=validate_research_package(slug,base,epc_formal_job=job,epc_broker_root=broker_root)
    require(det.get("status")=="PASS" and det.get("contextPreparationAllowed" if preparation else "formalReviewAllowed") is True and det.get("publicationAllowed") is False and det.get("policyVersion")=="1.1.0-epc-formal","EPC_FORMAL_CONTEXT_DETERMINISTIC")
    # Same real public source / semantic gate before the actual author-independent review.
    guard=("import{readFileSync}from'node:fs';import{assertPublicResearch,assertNoVerifierMaterial}from'./scripts/public-evidence-guard.mjs';import{assertSemanticQuality}from'./scripts/semantic-quality.mjs';import{validateEpcReaderHtml}from'./scripts/epc-reader-renderer.mjs';const p=JSON.parse(readFileSync(process.argv[1],'utf8')),h=readFileSync(process.argv[2],'utf8'),a=JSON.parse(process.argv[3]);assertPublicResearch(p);assertNoVerifierMaterial(h,'formal EPC HTML');if(a){validateEpcReaderHtml(p,h,{authorization:a})}else{assertSemanticQuality(p,h)}")
    reader_auth=({"mode":"FORMAL_PRIVATE_CANDIDATE_RENDER","slug":slug,"packageHash":job["packageHash"],"reportVersion":package["report"]["version"],"readerProfileHash":job["readerProfileHash"]} if job.get("readerProfileHash") else None)
    result=subprocess.run(["node","--input-type=module","-e",guard,str(p),str(html),json.dumps(reader_auth)],cwd=base,capture_output=True,timeout=30)
    require(result.returncode==0,"EPC_FORMAL_CONTEXT_PUBLIC_GUARD")
    ev=inspect_sources_and_evidence(package,root_dir=base,slug=slug);entries,restricted,unavailable=_build_source_evidence_for_gemini(package,ev);require(not restricted and not unavailable,"EPC_FORMAL_CONTEXT_SOURCE_UNAVAILABLE")
    sections,full_report,report_text=_build_report_sections_context(package,base,slug)
    require(full_report and report_text and full_report["sha256"]==job["reportHash"],"EPC_FORMAL_CONTEXT_ACTUAL_HTML_HASH")
    from .epc_reader_context import is_reader_html,bind_reader_report
    if is_reader_html(report_text):
        require(job.get("readerProfileHash"),"EPC_FORMAL_CONTEXT_READER_AUTHORIZATION")
        sections,full_report=bind_reader_report(package,html.read_bytes(),expected_reader_profile_hash=job["readerProfileHash"],expected_report_hash=job["reportHash"])
    else:
        require(not job.get("readerProfileHash"),"EPC_FORMAL_CONTEXT_WRONG_RENDERER")
    checks={k:det.get(k) for k in ("status","ok","counts","blockedIds","notVerifiedIds","advisoryNotVerifiedIds","missingRequiredSources","checks")}
    artifact={**det["hashes"],"sourceHash":sha256_canonical(package["sources"]),"reportHash":full_report["sha256"]}
    if job.get("readerProfileHash"):artifact["readerProfileHash"]=job["readerProfileHash"]
    context={"company":package["company"],"package":package,"deterministicChecks":checks,"reportSections":sections,"sourceEvidence":entries,"fullReport":full_report,"reportText":report_text,"formalArtifactHashes":artifact}
    context=prepare_generic_citations(context,base,epc_broker_root=broker_root)
    if det.get("epcBrokerCoverageProofHash"):context["_epcBrokerCoverageProofHash"]=det["epcBrokerCoverageProofHash"]
    if not preparation:require(sha256_canonical(context)==job["reviewContextHash"],"EPC_FORMAL_CONTEXT_TRUSTED_LEDGER_HASH")
    legacy=split_review_context_into_batches(context,couple_claims_to_sources=True,max_prompt_chars=23000)
    return context,legacy

def prepare_formal_context(slug,root,job,broker_root):
    return _build_formal_context(slug,root,job,broker_root,preparation=False)

def prepare_context_for_approval(slug,root,job,broker_root):
    return _build_formal_context(slug,root,job,broker_root,preparation=True)

def run_from_existing_epc_job(*,slug,root,state_root,broker_root,trusted_job_identity,trusted_worker_root,required_closure_paths,max_new_calls=0,revalidate_only=False,**trusted_extractors):
    # Existing private Runner invokes only after acquiring its ordinary lock and
    # persisting independent actual controller identity; no external task can set it.
    job=load_epc_job_approval(state_root,**trusted_job_identity)
    context,legacy=prepare_formal_context(slug,root,job,broker_root)
    private=Path(root).resolve()/".research-verification"/slug
    approval=load_formal_controller_approval(private,trusted_expected=job,context=context,trusted_worker_root=trusted_worker_root,required_closure_paths=required_closure_paths)
    if revalidate_only:return revalidate_epc_formal_review(context,legacy,root,approval,**trusted_extractors)
    return run_formal_epc_review(context,legacy,root,approval,max_new_calls=max_new_calls,**trusted_extractors)

def run_signer_dispatch(*,root,slug,private_state_root,dispatch_file):
    """Actual future private signer subprocess path, replay only. The dispatch
    bytes are authorized by the same existing job result, not by task metadata.
    """
    from .epc_controller import EPC_FORMAL_RELEASE_ENABLED
    from .epc_review_plan import sha
    require(EPC_FORMAL_RELEASE_ENABLED is True,"EPC_SIGNER_DISPATCH_FEATURE_OFF")
    base=Path(root).resolve();private=base/".research-verification"/slug
    dispatch=Path(dispatch_file)
    require(private.resolve()==private and dispatch==private/"epc-signer-dispatch.json" and dispatch.resolve()==dispatch and dispatch.is_file(),"EPC_SIGNER_DISPATCH_PRIVATE_PATH")
    raw=dispatch.read_bytes();doc=json.loads(raw)
    require(set(doc)=={"schemaVersion","jobIdentity","trustedWorkerRoot","brokerRoot","requiredClosurePaths","extractorModule","composerModule"} and doc["schemaVersion"]=="1.1.0","EPC_SIGNER_DISPATCH_SCHEMA")
    job=load_epc_job_approval(private_state_root,**doc["jobIdentity"])
    require(job["dispatchManifestSha256"]==sha(raw) and job["slug"]==slug,"EPC_SIGNER_DISPATCH_LEDGER_HASH")
    result=run_from_existing_epc_job(slug=slug,root=base,state_root=private_state_root,broker_root=doc["brokerRoot"],trusted_job_identity=doc["jobIdentity"],trusted_worker_root=doc["trustedWorkerRoot"],required_closure_paths=doc["requiredClosurePaths"],max_new_calls=0,revalidate_only=True,extractor_module=doc["extractorModule"],composer_module=doc["composerModule"])
    require(dispatch.read_bytes()==raw and result["newTransportCalls"]==0,"EPC_SIGNER_DISPATCH_CHANGED")
    return result

def main():
    import argparse
    parser=argparse.ArgumentParser();parser.add_argument("--signer-replay",action="store_true");parser.add_argument("--root",required=True);parser.add_argument("--slug",required=True);parser.add_argument("--private-state-root",required=True);parser.add_argument("--dispatch",required=True)
    a=parser.parse_args()
    try:
        require(a.signer_replay,"EPC_SIGNER_REPLAY_ONLY")
        result=run_signer_dispatch(root=a.root,slug=a.slug,private_state_root=a.private_state_root,dispatch_file=a.dispatch);print(json.dumps(result));return 0
    except (OSError,ValueError,KeyError,TypeError,RuntimeError):
        print(json.dumps({"ok":False,"reason":"EPC_SIGNER_TRUSTED_REPLAY_BLOCKED","modelInvoked":False}));return 1
if __name__=="__main__":raise SystemExit(main())
