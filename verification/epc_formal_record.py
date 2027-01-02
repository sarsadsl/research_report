"""Ordinary EPC final review record/replay controller, feature OFF.
No model invocation is possible until trusted formal approval and explicit
production controller activation. Existing V1 review command is unchanged.
"""
import os,json,subprocess,tempfile
from pathlib import Path
from .epc_review_plan import require,canonical,sha
from .epc_transport_gate import prepare_formal_epc_transport,authenticated_epc_specs
from .codex_review import run_codex_review,build_codex_transport_prompt,CODEX_MODEL,_get_executable
from .gemini_review import GeminiReviewResult
from .hashing import sha256_canonical,sha256_text
from .model_route import identity_fields,LUNA
from .epc_signer_binding import assert_epc_after_final_replay
from .codex_primary import compare_final_replay

def checked_formal_artifact_hashes(context,receipt):
    """Bind the versioned reader identity privately; public certificate remains strict."""
    artifact=context.get("formalArtifactHashes",{})
    required={"packageHash","manifestHash","profileHash","sourceHash","reportHash","policyHash","verifierCodeHash","evidenceHash","recomputeHash","checksHash"}
    reader=context.get("fullReport",{}).get("readerProfileHash")
    if reader is not None:
        required.add("readerProfileHash")
        require(artifact.get("readerProfileHash")==reader,"EPC_FINAL_RECORD_READER_PROFILE_BINDING")
    require(set(artifact)==required and all(isinstance(v,str) and len(v)==64 and all(c in "0123456789abcdef" for c in v) for v in artifact.values()) and artifact["packageHash"]==receipt["packageHash"] and artifact["reportHash"]==context["fullReport"]["sha256"],"EPC_FINAL_RECORD_TRUSTED_ARTIFACT_HASHES")
    return dict(artifact)


def formal_model_invoked(summary):
    # The zero-budget stop adds a trace marker without invoking a model.
    # A completed authentic checkpoint still reflects prior model execution.
    return summary.get("newTransportCalls",0)>0 or summary.get("completedBatches",0)>0

def build_formal_review_record(context,prepared,result):
    """Convert the actual existing transport result, never a task-supplied PASS."""
    from .epc_controller import EPC_FORMAL_RELEASE_ENABLED
    require(EPC_FORMAL_RELEASE_ENABLED is True,"EPC_FINAL_RECORD_FEATURE_OFF")
    require(isinstance(result,GeminiReviewResult),"EPC_FINAL_RECORD_TRANSPORT_RESULT")
    specs=authenticated_epc_specs(context,prepared,primary=True,checkpoint_dir=prepared.checkpoint_dir)
    require(context["deterministicChecks"]["status"]=="PASS","EPC_FINAL_RECORD_DETERMINISTIC")
    d=result.to_dict();s=d["summary"];m=d["metadata"]
    complete=d["ok"] and d["status"] in ("PASS","PASS_WITH_P2") and s.get("plannedBatches")==s.get("completedBatches")==len(specs) and s.get("incompleteBatches")==s.get("unattemptedBatches")==0
    if complete:
        require(d["model"]==CODEX_MODEL and m.get("provider")=="codex-primary" and m.get("requestedReasoningEffort")=="max" and m.get("routePolicy")==identity_fields(LUNA)["routePolicy"],"EPC_FINAL_RECORD_ROUTE")
        require(len(d["batches"])==len(specs) and all(t["wrapperStatus"]=="CODEX_SUCCESS" and t["scope"]==sp.scope and t["batchId"]==sp.batch_id and t["promptSha256"]==sha256_text(build_codex_transport_prompt(sp,primary=True)) and t.get("routeTelemetry") is not None for t,sp in zip(d["batches"],specs)),"EPC_FINAL_RECORD_EXACT_BATCHES")
        counts=s["severityCounts"];require(counts.get("P0")==counts.get("P1")==0,"EPC_FINAL_RECORD_FINDING_POLICY")
    receipt=prepared["receipt"];bind=prepared["binding"];package=context["package"]
    artifact=checked_formal_artifact_hashes(context,receipt)
    return {"schemaVersion":"1.1.0","policyVersion":"1.1.0-epc-formal","slug":package["company"]["slug"],"status":d["status"] if complete else "BLOCKED","ok":bool(complete),"deterministicStatus":"PASS","model":d["model"],"modelInvoked":formal_model_invoked(s),"reviewProvider":m.get("provider"),"assuranceLevel":"internal-primary-review","reviewerVersion":m.get("reviewerVersion",""),"reviewedReportHash":context["fullReport"]["sha256"],"fallbackReason":"","agyVersion":"","reviewFailureCode":m.get("errorCode"),"hashes":{**artifact,"epcReceiptHash":receipt["receiptHash"],"epcScopeHash":bind["epcScopeHash"],"epcUnitPlanHash":bind["epcUnitPlanHash"],"extractorCodeManifestHash":receipt["extractorCodeManifestHash"],"contextHash":sha256_canonical(context)},"promptSha256":d["promptSha256"],"responseSha256":d["responseSha256"],"findingSummary":s.get("severityCounts",{}),"findings":d["findings"],"p3Notes":d["p3Notes"],"blockedReasons":d["blockedReasons"],"restrictedSourceIds":[],"unavailableSourceIds":[],"sourceEvidenceSummary":{"complete":True,"exactScopeHash":bind["epcScopeHash"]},"batches":d["batches"],"priorExactManifestSha256":None,"routeTelemetrySummary":sha(canonical([t.get("routeTelemetry") for t in d["batches"]])),"reviewExecution":{k:s.get(k,0) for k in ("plannedBatches","completedBatches","incompleteBatches","unattemptedBatches","newTransportCalls","replayedExactBatches","replayedPriorRevisionBatches")},"reviewedAtUtc":d["completedAtUtc"],"signingAllowed":False}

def _private_final_path(prepared):
    path=prepared.checkpoint_dir.parent/"epc-formal-review.json"
    require(path.resolve()==path and path.parent.is_dir(),"EPC_FINAL_RECORD_PRIVATE_PATH")
    return path

def run_formal_epc_review(context,legacy_specs,root,approval,*,max_new_calls,**trusted_extractors):
    prepared=prepare_formal_epc_transport(context,legacy_specs,root,approval,**trusted_extractors)
    require(type(max_new_calls) is int and max_new_calls>=0,"EPC_FORMAL_REVIEW_BUDGET")
    result=run_codex_review(context,primary=True,checkpoint_dir=prepared.checkpoint_dir,max_new_calls=max_new_calls,epc_prepared=prepared,timeout_seconds=240)
    record=build_formal_review_record(context,prepared,result)
    if record["ok"] is not True:return {"status":"BLOCKED","record":record,"signingAllowed":False}
    # Final private immutable record, exact completion only.
    output=_private_final_path(prepared);raw=canonical(record)
    if output.exists():require(output.read_bytes()==raw,"EPC_FINAL_RECORD_ALREADY_EXISTS")
    else:
        fd,tmp=tempfile.mkstemp(prefix=".epc-formal-",dir=output.parent)
        try:
            with os.fdopen(fd,"wb") as f:f.write(raw);f.flush();os.fsync(f.fileno())
            os.link(tmp,output)  # never overwrite an existing final record
        finally:Path(tmp).unlink(missing_ok=True)
    return {"status":record["status"],"reviewRecordHash":sha(raw),"recordPath":str(output),"signingAllowed":False}

def revalidate_epc_formal_review(context,legacy_specs,root,approval,**trusted_extractors):
    prepared=prepare_formal_epc_transport(context,legacy_specs,root,approval,**trusted_extractors)
    output=_private_final_path(prepared);raw=output.read_bytes();original=json.loads(raw)
    require(original["ok"] is True and original["status"] in ("PASS","PASS_WITH_P2"),"EPC_FINAL_RECORD_GENUINE_COMPLETE_REVIEW")
    def version_only(args,**kwargs):
        require(args[1:]==["--version"],"EPC_SIGNER_INFERENCE_FORBIDDEN")
        return subprocess.run([_get_executable("codex",kwargs["env"],None),"--version"],**kwargs)
    replayed=run_codex_review(context,primary=True,checkpoint_dir=prepared.checkpoint_dir,max_new_calls=0,epc_prepared=prepared,runner=version_only,timeout_seconds=240)
    replay=build_formal_review_record(context,prepared,replayed)
    n=compare_final_replay(original,replay)
    proof=assert_epc_after_final_replay(original,replay,prepared,enabled=True)
    require(n==proof["completedBatches"] and output.read_bytes()==raw,"EPC_FINAL_RECORD_CHANGED")
    review_hash=sha(raw);package=context["package"];bind=prepared["binding"];receipt=prepared["receipt"]
    extension_fields=("industryProfiles","industryMetrics","segmentGroups","estimateCohorts","priceSnapshots","valuationReferences","reportCoverage","sectionEligibility","publicFindings","brokerCoveragePublic","sourcePrivacy","epcContractRealization")
    telemetry=[t["routeTelemetry"] for t in original["batches"]]
    tiers={t.get("actualServiceTier") for t in telemetry}
    route=identity_fields(LUNA)
    # Reader identity is inside the exact reviewed context and immutable
    # profile file hash; do not extend the strict public certificate schema.
    public_artifact={k:v for k,v in context["formalArtifactHashes"].items() if k!="readerProfileHash"}
    if context["formalArtifactHashes"].get("readerProfileHash"):
        require(context["formalArtifactHashes"]["readerProfileHash"]==context["fullReport"].get("readerProfileHash"),"EPC_CERT_READER_PROFILE_BINDING")
    expected={"formalSchemaVersion":"1.1.0","slug":package["company"]["slug"],"packageVersion":package["packageVersion"],"reportVersion":package["report"]["version"],"asOfDate":package["asOfDate"],
              "hashes":{**public_artifact,"reviewRecordHash":review_hash,"promptSha256":original["promptSha256"],"responseSha256":original["responseSha256"]},
              "epcBinding":{"epcSourceReceiptHash":receipt["receiptHash"],"epcScopeHash":bind["epcScopeHash"],"epcUnitPlanHash":bind["epcUnitPlanHash"],"extractorCodeManifestHash":receipt["extractorCodeManifestHash"],"sourceContextHash":sha256_canonical(context),"configuredProfileHash":route["configuredProfileHash"],"routeTelemetryHash":sha(canonical(telemetry)),"epcExtensionHash":sha256_canonical({k:package[k] for k in extension_fields}),"completedBatches":n,"epcUnitCount":bind["epcUnitCount"],"epcReferenceCount":bind["epcReferenceCount"],"reviewReasoningEffort":"max","reviewRoutePolicy":route["routePolicy"],"requestedServiceTier":route["requestedServiceTier"],"observedServiceTier":"priority" if tiers=={"priority"} else None}}
    return {**proof,"reviewRecordHash":review_hash,"expected":expected,"reviewedAtUtc":original["reviewedAtUtc"],"reviewerVersion":original["reviewerVersion"],"status":original["status"],"findingCounts":original["findingSummary"],"signingAllowed":False}
