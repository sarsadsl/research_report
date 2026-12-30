"""Raw-source replay gate for exact user-approved EPC extraction plans.
The approval hash is supplied by the trusted release controller, not the package or model.
Staged feature is deliberately off until controller and signer integration is activated.
"""
from pathlib import Path
from datetime import date
from .epc_review_plan import canonical,sha,require,build_epc_review_scope
from .epc_schema_v11 import validate_package
from .hashing import sha256_canonical

def replay_approved_epc_plan(package, plan, raw_registry, *, expected_plan_hash, extract_financial, extract_pipeline, extract_comparison, compose, trusted_code_manifest_hash=None, enabled=False):
    require(enabled is True,"EPC_RECEIPT_GATE_DISABLED")
    require(package.get("schemaVersion")=="1.1.0" and not validate_package(package),"EPC_INVALID_PACKAGE")
    require(expected_plan_hash==sha(canonical(plan)),"EPC_APPROVED_PLAN_HASH_MISMATCH")
    require(set(plan)=={"financial","pipeline","comparisons"} and isinstance(plan["financial"],list) and plan["financial"],"EPC_APPROVED_PLAN_SHAPE")
    sources={x["id"]:x for x in package["sources"]}; slug=package["company"]["slug"];ticker=package["company"]["ticker"]
    expected_ids=set();financial=[];pipelines=[];comparisons=[]
    for name,out,extract in (("financial",financial,extract_financial),("pipeline",pipelines,extract_pipeline),("comparisons",comparisons,extract_comparison)):
        require(isinstance(plan[name],list),"EPC_PLAN_LIST_REQUIRED")
        for spec in plan[name]:
            require(spec.get("slug")==slug and spec.get("ticker")==ticker,"EPC_PLAN_IDENTITY_MISMATCH")
            sid=spec["canonicalSourceId"];old=spec["sourceId"];source=sources.get(sid);reg=raw_registry.get(sid);digest=spec["rawSha256"]
            require((name,sid) not in expected_ids,"EPC_DUPLICATE_PLAN");expected_ids.add((name,sid))
            require(source and source.get("evidenceClass")=="official" and source.get("url")==spec["url"] and digest in source.get("notes",""),"EPC_CANONICAL_PLAN_BINDING")
            require(reg and reg.get("rawSha256")==digest and reg.get("url")==spec["url"],"EPC_PLAN_REGISTRY_BINDING")
            file=Path(reg["path"]);require(file.is_file() and sha(file.read_bytes())==digest,"EPC_PLAN_RAW_CHANGED")
            require(source.get("accessedDate")==spec["archivedSourceAccessedDate"] and source.get("publishedDate")==spec.get("archivedSourcePublishedDate"),"EPC_PLAN_CUTOFF_METADATA")
            asof=date.fromisoformat(package["asOfDate"]);accessed=date.fromisoformat(source["accessedDate"]);published=date.fromisoformat(source["publishedDate"]) if source.get("publishedDate") else None
            require(accessed<=asof and (published is None or published<=asof),"EPC_SOURCE_AFTER_ASOF")
            row=extract(spec,{**source,"id":old},file,package["asOfDate"]);row["sourceId"]=sid;row["originalArtifactSourceId"]=old;row["cutoffEvidence"]={"asOfDate":package["asOfDate"],"sourceAccessedDate":source["accessedDate"],"sourcePublishedDate":source.get("publishedDate"),"basis":"existing_archived_canonical_source_record_not_new_publication_date"};out.append(row)
    require(package["epcContractRealization"]==compose(financial,pipelines,comparisons),"EPC_ORIGINAL_RECEIPT_REPLAY_MISMATCH")
    proof=build_epc_review_scope(package,raw_registry)
    body={"schema":"epc-raw-replay-proof-v1","status":"RAW_REPLAY_VERIFIED_NOT_MODEL_REVIEWED","packageHash":sha256_canonical(package),"planHash":expected_plan_hash,"scopeHash":proof["scopeHash"],"financialReceipts":financial,"pipelineReceipts":pipelines,"comparisonReceipts":comparisons,"rawReplayCount":len(financial)+len(pipelines)+len(comparisons),"signingAllowed":False}
    if trusted_code_manifest_hash is not None:
        require(isinstance(trusted_code_manifest_hash,str) and len(trusted_code_manifest_hash)==64 and all(c in "0123456789abcdef" for c in trusted_code_manifest_hash),"EPC_EXTRACTOR_CLOSURE_HASH_INVALID")
        body["extractorCodeManifestHash"]=trusted_code_manifest_hash
    body["receiptHash"]=sha(canonical(body));return body
