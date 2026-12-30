"""Additional signer-only binding for v1.1, after genuine existing exact replay.
No independent publication authorization and no model calls. Feature remains off.
"""
from .epc_review_plan import require
from .codex_primary import compare_final_replay
from .codex_review import build_codex_transport_prompt
from .hashing import sha256_text

def assert_epc_after_final_replay(original,replayed,prepared,*,enabled=False):
    from .epc_controller import EPC_FORMAL_RELEASE_ENABLED
    require(enabled is True and EPC_FORMAL_RELEASE_ENABLED is True,"EPC_FORMAL_SIGNING_DISABLED")
    require(prepared.get("status")=="RAW_REPLAY_AND_PROMPT_PLAN_VERIFIED_NOT_MODEL_REVIEWED" and prepared.get("signingAllowed") is False,"EPC_RAW_REPLAY_PLAN_REQUIRED")
    # The ordinary existing signer replays genuine transport receipts, checks
    # actual model, complete batches, hashes, and PASS/PASS_WITH_P2.
    n=compare_final_replay(original,replayed)
    proof=prepared["receipt"];binding=prepared["binding"];specs=prepared["specs"]
    require(proof.get("status")=="RAW_REPLAY_VERIFIED_NOT_MODEL_REVIEWED" and original.get("hashes",{}).get("packageHash")==proof.get("packageHash"),"EPC_SIGNER_FULL_PACKAGE_HASH_MISMATCH")
    require(proof.get("extractorCodeManifestHash") and prepared.get("controllerCodeManifestHash")==proof.get("extractorCodeManifestHash"),"EPC_SIGNER_CODE_CLOSURE_MISMATCH")
    require(binding.get("epcSourceReceiptHash")==proof.get("receiptHash") and binding.get("epcScopeHash")==proof.get("scopeHash"),"EPC_SIGNER_RECEIPT_SCOPE_MISMATCH")
    batches=original.get("batches",[]);require(n==len(specs)==len(batches),"EPC_SIGNER_BATCH_COUNT_MISMATCH")
    for spec,record in zip(specs,batches):
        require(record.get("batchId")==spec.batch_id and record.get("scope")==spec.scope and record.get("promptSha256")==sha256_text(build_codex_transport_prompt(spec,primary=True)),"EPC_SIGNER_EXACT_PROMPT_OR_SCOPE_MISMATCH")
    extras=[s for s in specs if s.scope.get("epcUnitHash")]
    require(len(extras)==binding.get("epcUnitCount") and len({s.scope["epcUnitHash"] for s in extras})==len(extras),"EPC_SIGNER_EXTRA_COLLECTION_COVERAGE")
    # This does not create a signature; the ordinary Ed25519 gate remains responsible.
    return {"ok":True,"completedBatches":n,"epcUnitCount":len(extras),"epcScopeHash":binding["epcScopeHash"],"epcReceiptHash":binding["epcSourceReceiptHash"],"newTransportCalls":0}
