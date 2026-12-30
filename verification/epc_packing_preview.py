"""Lossless prompt packing diagnostic only; never a review or signing path."""
from collections import Counter
from copy import deepcopy
from .epc_review_plan import canonical,sha,require
from .gemini_review import _build_prompt_from_batch_payload,MAX_PROMPT_CHARS

def entry_hash(entry):return sha(canonical(entry))

def unit_record(spec):
    p=spec.context_payload
    # Complete original unit payload preserved except shared top-level batch ID,
    # common header and evidence stored exactly by content hash.
    data={k:deepcopy(v) for k,v in p.items() if k not in ("batch","header","sourceEvidence")}
    return {"originalBatchId":spec.batch_id,"originalPromptSha256":spec.prompt_sha256,"originalBatch":p["batch"],"headerHash":entry_hash(p["header"]),"data":data,"evidenceHashList":[entry_hash(e) for e in p.get("sourceEvidence",[])]}

def group_payload(specs):
    require(bool(specs),"EPC_PACK_EMPTY")
    records=[unit_record(s) for s in specs];header=deepcopy(specs[0].context_payload["header"])
    require(all(r["headerHash"]==entry_hash(header) for r in records),"EPC_PACK_HEADER_IDENTITY")
    evidence={}
    for spec in specs:
        for e in spec.context_payload.get("sourceEvidence",[]):evidence[entry_hash(e)]=deepcopy(e)
    scope={"kind":"epc-lossless-grouped-preview","sectionIds":sorted({x for s in specs for x in s.scope.get("sectionIds",[])}),"collections":sorted({x for s in specs for x in s.scope.get("collections",[])}),"sourceIds":sorted({x for s in specs for x in s.scope.get("sourceIds",[])}),"unitManifestHash":entry_hash(records),"originalBatchIds":[s.batch_id for s in specs]}
    return {"batch":{"batchId":"batch-999","batchIndex":999,"totalBatches":999,"scope":scope},"header":header,"deterministicChecks":{},"packageSlice":{},"reportSections":[],"sourceEvidence":[],"epcLosslessGroupedPreview":{"instruction":"Review each named original unit independently, including all exact original source excerpts resolved by evidenceHashList and its own original data. No unit may be skipped; record every unit identity and verdict separately.","unitManifest":records,"rawEvidenceByExactHash":evidence}}

def verify_group(payload,specs):
    grouped=payload["epcLosslessGroupedPreview"];records=grouped["unitManifest"];evidence=grouped["rawEvidenceByExactHash"];header=payload["header"];scope=payload["batch"]["scope"]
    require(len(records)==len(specs) and scope["unitManifestHash"]==entry_hash(records) and scope["originalBatchIds"]==[s.batch_id for s in specs],"EPC_PACK_MANIFEST_IDENTITY")
    require(all(entry_hash(e)==hid for hid,e in evidence.items()),"EPC_PACK_RAW_EVIDENCE_HASH")
    used=set()
    for r,s in zip(records,specs):
        require(r==unit_record(s) and r["headerHash"]==entry_hash(header),"EPC_PACK_UNIT_CHANGED")
        require(all(h in evidence for h in r["evidenceHashList"]),"EPC_PACK_EVIDENCE_MISSING")
        used.update(r["evidenceHashList"])
        restored={**r["data"],"batch":r["originalBatch"],"header":header,"sourceEvidence":[evidence[h] for h in r["evidenceHashList"]]}
        require(canonical(restored)==canonical(s.context_payload),"EPC_PACK_ORIGINAL_PAYLOAD_MISMATCH")
    require(used==set(evidence),"EPC_PACK_UNUSED_EVIDENCE")
    require(scope["sourceIds"]==sorted({x for s in specs for x in s.scope.get("sourceIds",[])}) and scope["collections"]==sorted({x for s in specs for x in s.scope.get("collections",[])}) and scope["sectionIds"]==sorted({x for s in specs for x in s.scope.get("sectionIds",[])}),"EPC_PACK_OUTER_SCOPE_CHANGED")
    return True

def diagnose_lossless_packing(specs,*,legacy_source_only=False):
    # No cross-kind packing requiring modified individual semantic verdict:
    # author claims/legacy units remain distinct; exact same common header
    # and no more than 3 original units per proposed grouped review.
    groups=[];cur=[];kind=None
    lengths=[];c=Counter()
    for s in specs:
        si=s.scope;typ="epc" if si.get("epcUnitHash") else ("section" if si.get("kind")=="report-section-metadata" else "legacy")
        c[typ]+=1
        # Keep all original legacy author/financial scopes exactly as planned.
        # Diagnostic first focuses on typed units and repeated metadata.
        if typ=="legacy" and legacy_source_only and si.get("kind")=="source-evidence":typ="original-source-only"
        if typ=="legacy":
            if cur:groups.append(cur);cur=[]
            groups.append([s]);kind=None;continue
        trial=[*cur,s]
        if cur and (kind!=typ or len(trial)>3 or len(_build_prompt_from_batch_payload(group_payload(trial)))>MAX_PROMPT_CHARS):
            groups.append(cur);trial=[s]
        cur=trial;kind=typ
    if cur:groups.append(cur)
    for g in groups:
        if len(g)>1:
            payload=group_payload(g);require(verify_group(payload,g),"EPC_PACK_VERIFY_FAILED");length=len(_build_prompt_from_batch_payload(payload));require(length<=MAX_PROMPT_CHARS,"EPC_PACK_CAP");lengths.append(length)
        else:lengths.append(g[0].prompt_char_length)
    require([s.batch_id for g in groups for s in g]==[s.batch_id for s in specs],"EPC_PACK_OVERALL_COVERAGE")
    scopes=Counter(s.scope.get("kind") for s in specs)
    collections=Counter(c for s in specs for c in s.scope.get("collections",[]))
    checks=Counter(c.get("category") for s in specs for c in s.context_payload.get("deterministicChecks",{}).get("checks",[]))
    bodies=[e for s in specs for e in s.context_payload.get("sourceEvidence",[])]
    rawHashes={entry_hash(e) for e in bodies}
    sources={e.get("fileSha256") for e in bodies if e.get("fileSha256")}
    return {"composition":{"scopeKindCounts":dict(scopes),"collectionBatchCountsOverlapping":dict(collections),"deterministicCheckCategoryCounts":dict(checks),"sourceEvidenceOccurrences":len(bodies),"distinctExactEvidenceEntries":len(rawHashes),"distinctOriginalFiles":len(sources),"repeatedExactEvidenceOccurrences":len(bodies)-len(rawHashes)},"status":"LOSSLESS_GROUPING_DIAGNOSTIC_ONLY_NOT_AUTHORIZED_FOR_REVIEW","originalCount":len(specs),"proposedCount":len(groups),"savedPrompts":len(specs)-len(groups),"scopeCounts":dict(c),"groupedCount":sum(len(g)>1 for g in groups),"maxPromptChars":max(lengths),"groupManifestHash":entry_hash([[unit_record(s) for s in g] for g in groups]),"modelInvoked":False,"signingAllowed":False}
