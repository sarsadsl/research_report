"""Feature-OFF grouped independent-review response/receipt adapter.
This never invokes models or signs; controller still needs a real grouped
transport caller and final certificate integration before feature activation.
"""
from copy import deepcopy
from pathlib import Path
import json
from jsonschema import Draft202012Validator
from .epc_review_plan import require
from .epc_packing_preview import group_payload,verify_group,entry_hash
from .gemini_review import _build_prompt_from_batch_payload,MAX_PROMPT_CHARS,validate_and_normalize_finding,evaluate_findings_decision
from .hashing import sha256_text,sha256_canonical
from .codex_review import _RESPONSE_SCHEMA,_checkpoint_read
from .model_route import identity_fields,LUNA

EPC_GROUP_REVIEW_ENABLED=False
_SCOPE=deepcopy(_RESPONSE_SCHEMA["properties"]["reviewedScope"])
_FINDINGS=deepcopy(_RESPONSE_SCHEMA["properties"]["findings"])
_FINDINGS["items"]["properties"]["severity"]={"type":"string","enum":["P0","P1","P2","P3"]}
_STR={"type":"string","minLength":1}
_HASH={"type":"string","pattern":"^[0-9a-f]{64}$"}
UNIT_SCHEMA={"type":"object","additionalProperties":False,"required":["originalBatchId","originalPromptSha256","reviewedScope","evidenceHashList","summary","findings"],"properties":{"originalBatchId":_STR,"originalPromptSha256":_HASH,"reviewedScope":_SCOPE,"evidenceHashList":{"type":"array","items":_HASH},"summary":_STR,"findings":_FINDINGS}}
GROUP_RESPONSE_SCHEMA={"type":"object","additionalProperties":False,"required":["schemaVersion","groupBatchId","groupManifestHash","units"],"properties":{"schemaVersion":{"const":"1.1.0-epc-group-review"},"groupBatchId":_STR,"groupManifestHash":_HASH,"units":{"type":"array","minItems":1,"maxItems":3,"items":UNIT_SCHEMA}}}
PROMPT_PREFIX="Grouped independent review protocol: override the single-unit output shape in the common legacy instructions. Return exactly the supplied group response schema. For each listed original unit separately verify all its facts, source citations, policy and findings; echo originalBatchId/originalPromptSha256, exact reviewedScope and evidenceHashList. Never report a group-wide PASS in place of individual unit review. Return all P0/P1/P2/P3 findings for every unit.\n"

def strict_group_response(text,payload,specs):
    require(verify_group(payload,specs),"EPC_GROUP_SPEC_COVERAGE")
    def no_duplicates(pairs):
        row=dict(pairs);require(len(row)==len(pairs),"EPC_GROUP_DUPLICATE_JSON_KEY");return row
    try:doc=json.loads(text,object_pairs_hook=no_duplicates)
    except (ValueError,TypeError) as exc:raise ValueError("EPC_GROUP_RESPONSE_FORMAT") from exc
    require(not list(Draft202012Validator(GROUP_RESPONSE_SCHEMA).iter_errors(doc)),"EPC_GROUP_RESPONSE_SCHEMA")
    scope=payload["batch"]["scope"];require(doc["groupBatchId"]==payload["batch"]["batchId"] and doc["groupManifestHash"]==scope["unitManifestHash"],"EPC_GROUP_RESPONSE_IDENTITY")
    records=payload["epcLosslessGroupedPreview"]["unitManifest"];units=doc["units"]
    require(len(units)==len(records) and [u["originalBatchId"] for u in units]==[r["originalBatchId"] for r in records],"EPC_GROUP_UNIT_COVERAGE")
    counts={"P0":0,"P1":0,"P2":0,"P3":0};findings=[]
    for unit,record,spec in zip(units,records,specs):
        expected={k:sorted(spec.scope.get(k,[])) for k in ("sectionIds","collections","sourceIds")}
        require(unit["originalPromptSha256"]==record["originalPromptSha256"] and unit["evidenceHashList"]==record["evidenceHashList"] and unit["reviewedScope"]==expected,"EPC_GROUP_UNIT_EVIDENCE_MISMATCH")
        for f in unit["findings"]:
            require(set(f["sourceIds"]).issubset(set(expected["sourceIds"])),"EPC_GROUP_FINDING_SOURCE_SCOPE")
            counts[f["severity"]]+=1;findings.append({"originalBatchId":spec.batch_id,"finding":f})
    return {"status":"GROUP_RESPONSE_STRUCTURE_CHECKED_NOT_AUTHENTICATED","preliminarySeverityDecision":"BLOCKED" if counts["P0"] or counts["P1"] or any(f["finding"]["severity"]=="P2" and not f["finding"]["disclosureLocation"] for f in findings) else ("PASS_WITH_P2" if counts["P2"] else "PASS"),"unitCount":len(units),"findingCounts":counts,"findings":findings,"parsed":doc,"responseSha256":sha256_text(text),"signingAllowed":False}

def _require_live_feature():
    from .epc_controller import EPC_FORMAL_RELEASE_ENABLED
    require(EPC_FORMAL_RELEASE_ENABLED is True and EPC_GROUP_REVIEW_ENABLED is True,"EPC_GROUP_FORMAL_FEATURE_OFF")

def prepare_grouped_transport(specs,group_id,index,total):
    """Future controller route, currently hard disabled, no transport invoked."""
    _require_live_feature()
    payload=group_payload(specs);payload["batch"].update(batchId=group_id,batchIndex=index,totalBatches=total)
    require(verify_group(payload,specs),"EPC_GROUP_SCOPE_RECONSTRUCTION")
    prompt=PROMPT_PREFIX+_build_prompt_from_batch_payload(payload)
    require(len(prompt)<=MAX_PROMPT_CHARS,"EPC_GROUP_ACTUAL_TRANSPORT_CAP")
    return {"payload":payload,"prompt":prompt,"promptHash":sha256_text(prompt),"responseSchema":deepcopy(GROUP_RESPONSE_SCHEMA),"modelInvoked":False}

def authenticate_grouped_receipt(private_job_root,checkpoint_binding,prepared,specs,cli_version,review_context):
    """Future controller-only exact receipt path; no caller-provided verdict.
    Re-authenticate genuine existing Codex transport envelope from pinned job
    directory; no external path/prior receipt substitution.
    """
    _require_live_feature()
    payload=prepared["payload"];require(verify_group(payload,specs),"EPC_GROUP_SCOPE_RECONSTRUCTION")
    prompt=PROMPT_PREFIX+_build_prompt_from_batch_payload(payload)
    require(prepared["prompt"]==prompt and prepared["promptHash"]==sha256_text(prompt) and len(prompt)<=MAX_PROMPT_CHARS,"EPC_GROUP_TRANSPORT_PROMPT_IDENTITY")
    for k in ("packageHash","reportHash","contextHash","verifierCodeHash"):
        v=checkpoint_binding.get(k);require(isinstance(v,str) and len(v)==64 and all(c in "0123456789abcdef" for c in v),"EPC_GROUP_CHECKPOINT_BINDING")
    require(checkpoint_binding["contextHash"]==sha256_canonical(review_context) and checkpoint_binding["packageHash"]==sha256_canonical(review_context["package"]) and checkpoint_binding["reportHash"]==review_context["fullReport"]["sha256"] and checkpoint_binding.get("schemaHash")==sha256_canonical(GROUP_RESPONSE_SCHEMA),"EPC_GROUP_CURRENT_CONTEXT_SCHEMA_BINDING")
    route=identity_fields(LUNA);require(all(checkpoint_binding.get(k)==v for k,v in route.items()),"EPC_GROUP_ROUTE_BINDING")
    identity={**checkpoint_binding,"cliVersion":cli_version,"batchId":payload["batch"]["batchId"],"batchIndex":payload["batch"]["batchIndex"],"scopeHash":sha256_canonical(payload["batch"]["scope"]),"promptHash":sha256_text(prompt)}
    root=Path(private_job_root);require(root.is_absolute() and root.resolve()==root and root.is_dir(),"EPC_GROUP_PRIVATE_ROOT")
    receipt_dir=root/"epc-group-review-checkpoints";require(receipt_dir.resolve()==receipt_dir and receipt_dir.is_dir(),"EPC_GROUP_PRIVATE_RECEIPT_DIR")
    receipt_file=receipt_dir/("batch-"+sha256_canonical(identity)+".json")
    receipt=_checkpoint_read(receipt_file,identity);require(receipt is not None,"EPC_GROUP_AUTHENTIC_TRANSPORT_RECEIPT_MISSING")
    result=strict_group_response(receipt["response"],payload,specs);require(result["responseSha256"]==receipt["responseHash"],"EPC_GROUP_RESPONSE_HASH")
    normalized=[validate_and_normalize_finding(f["finding"],batch_id=f["originalBatchId"],review_context=review_context,model=receipt["actualModel"],agy_version=cli_version,reviewed_at_utc=receipt["completedAt"],prompt_sha256=identity["promptHash"],response_sha256=receipt["responseHash"]) for f in result["findings"]]
    decision,active,p3,blocked=evaluate_findings_decision(normalized)
    return {**result,"formalFindingDecision":decision,"blockedReasons":blocked,"identity":identity,"receiptFileHash":entry_hash(json.loads(receipt_file.read_bytes())),"groupManifestHash":payload["batch"]["scope"]["unitManifestHash"],"originalUnitIds":[s.batch_id for s in specs],"signingAllowed":False}
