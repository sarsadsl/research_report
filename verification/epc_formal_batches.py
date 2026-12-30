"""Versioned extra-scope planning, using the existing authenticated review prompt/spec format.
Staged only: no production caller until official receipt replay and broker source
binding are wired into codex_primary and deterministic validator. Never invokes models.
"""
from copy import deepcopy
from .epc_review_plan import expected_epc_units,canonical,sha,require
from .gemini_review import ReviewBatchSpec, _build_prompt_from_batch_payload, _referenced_source_ids, MAX_PROMPT_CHARS, validate_review_context, split_review_context_into_batches
from .hashing import sha256_text

def extend_epc_batch_specs(context,legacy_specs,raw_registry,source_receipt_hash,*,enabled=False,max_prompt_chars=MAX_PROMPT_CHARS,consolidate_privacy=False):
    require(enabled is True,"EPC_FORMAL_BATCH_PLANNING_DISABLED")
    require(isinstance(source_receipt_hash,str) and len(source_receipt_hash)==64 and all(c in "0123456789abcdef" for c in source_receipt_hash),"EPC_RECEIPT_HASH_REQUIRED")
    package=context["package"]; require(package.get("schemaVersion")=="1.1.0","EPC_SCHEMA_VERSION")
    validated=validate_review_context(context); evidence_by_id=validated["evidenceById"]
    plan=expected_epc_units(package,raw_registry,consolidate_privacy=consolidate_privacy)
    # This is a planning identity, not proof that the supplied receipt hash was authenticated.
    # The production caller must first independently replay and validate the raw receipt envelope.
    bind={"schemaVersion":"1.1.0","epcScopeHash":plan["scopeHash"],"epcUnitPlanHash":sha(canonical(plan)),"epcSourceReceiptHash":source_receipt_hash,"epcUnitCount":plan["unitCount"],"epcReferenceCount":plan["referenceCount"]}
    for field in ("_epcAuthorScopeHash","_epcPipelineScopeHash","_epcMarketScopeHash"):
        if context.get(field):bind[field[1:]]=context[field]

    # Replan only the v1.1 legacy portion with reserved header/hash budget.
    # V1 exact prior prompt identities are never changed by this versioned branch.
    if any(spec.prompt_char_length>max_prompt_chars-1000 for spec in legacy_specs):
        legacy_specs=split_review_context_into_batches(context,couple_claims_to_sources=True,max_prompt_chars=max_prompt_chars-1000)
    if context.get("_isolatedClaimEvidence"):bind["epcAuthorClaimCount"]=len(context["_isolatedClaimEvidence"])
    payloads=[deepcopy(s.context_payload) for s in legacy_specs];require(bool(payloads),"EPC_LEGACY_REVIEW_MISSING")
    header=deepcopy(payloads[0]["header"]);header["epcFormalScope"]=bind
    header["epcReviewInstruction"]="Each EPC typed unit supplies an exact original canonical JSON pointer. Review that data against the original physical PDF pages if supplied. Absence of a value means not disclosed/unverified, never zero. For formulas retain same period, scope and currency; raw source page binding is not a review verdict."
    for unit in plan["units"]:
        pointer=unit["pointer"];key=pointer.split("/")[1]; value=unit["value"]
        sidset=set(_referenced_source_ids(value,set(evidence_by_id)))
        sidset.update(r["sourceId"] for r in unit["sourceReferences"]);require(sidset.issubset(evidence_by_id),"EPC_REVIEW_SOURCE_CONTEXT_MISSING")
        selected=[]
        metadata_manifest=unit.get("privacyMetadataManifest")
        metadata_context=None
        if metadata_manifest is not None:
            exact_ids={r["sourceId"] for r in metadata_manifest};require(exact_ids==sidset,"EPC_PRIVACY_METADATA_SCOPE_MISMATCH")
            from .epc_review_plan import verify_privacy_metadata_chunk
            verify_privacy_metadata_chunk(package,metadata_manifest,unit["privacyMetadataHash"],unit["privacyFullManifestHash"],unit["basisContext"]["canonicalIndices"])
            for row in metadata_manifest:
                sid=row["sourceId"];original=evidence_by_id[sid];reg=raw_registry.get(sid)
                require(all(original.get(k)==row[k] for k in ("title","provider","evidenceClass")) and reg and reg.get("url")==row["url"] and reg.get("rawSha256")==original.get("fileSha256"),"EPC_PRIVACY_METADATA_SOURCE_BINDING")
            covered={}
            for spec in legacy_specs:
                for entry in spec.context_payload.get("sourceEvidence",[]):
                    sid=entry.get("id")
                    if sid in exact_ids and entry.get("available") is True and entry.get("restricted") is False and entry.get("fileSha256")==evidence_by_id[sid].get("fileSha256") and entry.get("excerpt"):
                        covered.setdefault(sid,spec.prompt_sha256)
            require(set(covered)==exact_ids,"EPC_PRIVACY_RAW_LEGACY_COVERAGE_MISSING")
            metadata_context={"sourcePrivacyMetadataManifest":metadata_manifest,"sourcePrivacyMetadataHash":unit["privacyMetadataHash"],"sourcePrivacyFullManifestHash":unit["privacyFullManifestHash"],"rawEvidenceCoveredInLegacySourceBatches":sorted(covered),"metadataOnly":True}
        coverage_manifest=unit.get("coverageMetadataManifest")
        if coverage_manifest is not None:
            collection=unit["coverageCollection"];require(sha(canonical(coverage_manifest))==unit["coverageMetadataHash"] and {sid for r in coverage_manifest for sid in r["sourceIds"]}==sidset,"EPC_COVERAGE_METADATA_BINDING")
            wanted={r["rowId"]:r["rowHash"] for r in coverage_manifest};covered={}
            for spec in legacy_specs:
                for row in spec.context_payload.get("packageSlice",{}).get(collection,[]):
                    if row.get("id") in wanted:
                        require(sha(canonical(row))==wanted[row["id"]],"EPC_COVERAGE_LEGACY_ROW_HASH_CHANGED");covered[row["id"]]=True
            require(set(covered)==set(wanted),"EPC_COVERAGE_LEGACY_ROW_MISSING")
            require(all(any(e.get("id")==sid and e.get("fileSha256")==evidence_by_id[sid].get("fileSha256") and e.get("available") is True and e.get("restricted") is False and e.get("excerpt") for spec in legacy_specs for e in spec.context_payload.get("sourceEvidence",[])) for sid in sidset),"EPC_COVERAGE_LEGACY_RAW_SOURCE_MISSING")
            metadata_context={"coverageMetadataManifest":coverage_manifest,"coverageMetadataHash":unit["coverageMetadataHash"],"coverageCollection":collection,"allOriginalRowsIncludedInLegacyDataScopes":True,"metadataOnly":True}
        for sid in sorted(sidset):
            if metadata_context is not None:continue
            original=evidence_by_id[sid];pages=[x for x in unit["sourcePages"] if x["sourceId"]==sid]
            if pages:
                require(all(p["fileSha256"]==original.get("fileSha256") for p in pages),"EPC_SOURCE_CONTEXT_HASH_MISMATCH")
                ex="\n".join(f"[Physical PDF page {p['pdfPage']}]\n"+p["excerpt"] for p in pages)
                selected.append({**original,"excerpt":ex,"citedPdfPages":[p["pdfPage"] for p in pages],"citedExcerptSha256":sha256_text(ex),"coverage":"exact EPC measure cited physical pages"})
            else:selected.append(original)
        scope={"kind":"package-collection","sectionIds":[],"collections":[key],"sourceIds":sorted(sidset),"unitName":"epc-v11:"+pointer,"epcUnitHash":unit["unitHash"]}
        payloads.append({"batch":{"scope":scope},"header":deepcopy(header),"deterministicChecks":{k:v for k,v in validated["deterministicChecks"].items() if k!="checks"},"packageSlice":{key:{"canonicalPointer":pointer,"canonicalValue":value,"periodBasis":unit["basisContext"],**(metadata_context or {})}},"reportSections":[],"sourceEvidence":selected})
    result=[];n=len(payloads)
    for i,payload in enumerate(payloads,1):
        scope=payload["batch"]["scope"];payload["header"]["epcFormalScope"]=bind
        batch_id=f"batch-{i:03d}";payload["batch"]={"batchId":batch_id,"batchIndex":i,"totalBatches":n,"scope":scope}
        prompt=_build_prompt_from_batch_payload(payload)
        require(len(prompt)<=max_prompt_chars,"EPC_FORMAL_PROMPT_LIMIT:"+str(scope.get("unitName","legacy")))
        result.append(ReviewBatchSpec(batch_id=batch_id,batch_index=i,total_batches=n,scope=scope,context_payload=payload,prompt=prompt,prompt_char_length=len(prompt),prompt_sha256=sha256_text(prompt)))
    appended=result[len(legacy_specs):];require([s.scope["epcUnitHash"] for s in appended]==[u["unitHash"] for u in plan["units"]],"EPC_FORMAL_UNIT_COVERAGE")
    # Every actual author claim must have its exact original-page/row set in one
    # complete bounded independent prompt; partial source-only scope is not proof.
    for claim_id,expected in context.get("_isolatedClaimEvidence",{}).items():
        matching=[]
        for spec in result[:len(legacy_specs)]:
            vals=spec.context_payload.get("packageSlice",{}).get("claims",[])
            if isinstance(vals,list) and any(c.get("id")==claim_id for c in vals if isinstance(c,dict)):
                offered=spec.context_payload.get("sourceEvidence",[]);ok=all(any(e.get("id")==sid and e.get("fileSha256")==src.get("fileSha256") and e.get("citedExcerptSha256")==src.get("citedExcerptSha256") for e in offered) for sid,src in expected.items())
                if ok:matching.append(spec)
        require(len(matching)>=1,"EPC_AUTHOR_COMPLETE_SCOPE_MISSING:"+claim_id)

    return result,bind


def plan_epc_after_raw_replay(context, legacy_specs, raw_registry, approved_plan, *, expected_plan_hash, extractor_api, trusted_code_manifest_hash=None, enabled=False, consolidate_privacy=False):
    """Trusted controller adapter; no model and no signing.
    extractor_api must be imported from the independently pinned worker code by
    the controller, never deserialized from a task/candidate. A live controller
    must additionally enforce the feature gate and exact extractor code closure.
    """
    require(enabled is True,"EPC_FORMAL_ADAPTER_DISABLED")
    from .epc_receipt_gate import replay_approved_epc_plan
    proof=replay_approved_epc_plan(context["package"],approved_plan,raw_registry,expected_plan_hash=expected_plan_hash,extract_financial=extractor_api["extract"],extract_pipeline=extractor_api["extract_pipeline"],extract_comparison=extractor_api["extract_comparison_snapshot"],compose=extractor_api["compose"],trusted_code_manifest_hash=trusted_code_manifest_hash,enabled=True)
    specs,bind=extend_epc_batch_specs(context,legacy_specs,raw_registry,proof["receiptHash"],enabled=True,consolidate_privacy=consolidate_privacy)
    require(bind["epcScopeHash"]==proof["scopeHash"],"EPC_AUTHENTIC_SCOPE_REPLAY_MISMATCH")
    return {"status":"RAW_REPLAY_AND_PROMPT_PLAN_VERIFIED_NOT_MODEL_REVIEWED","receipt":proof,"binding":bind,"specs":specs,"signingAllowed":False}
