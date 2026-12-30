"""Ordinary single-unit EPC transport bridge, explicitly feature OFF.
Only the trusted local controller may prepare the complete plan; no task JSON
may supply review specs. Existing V1 transport remains byte-for-byte identical.
"""
from pathlib import Path
from collections.abc import Mapping
from .epc_review_plan import require,canonical,sha
from .hashing import sha256_canonical,sha256_text
from .gemini_review import _build_prompt_from_batch_payload,MAX_PROMPT_CHARS

EPC_TRANSPORT_ENABLED=False

class PreparedEpcTransport(Mapping):
    """In-process controller object, never deserialized from candidate files."""
    def __init__(self,prepared,context_hash,checkpoint_dir):
        self._prepared=prepared;self.context_hash=context_hash;self.checkpoint_dir=checkpoint_dir
    def __getitem__(self,k):return self._prepared[k]
    def __iter__(self):return iter(self._prepared)
    def __len__(self):return len(self._prepared)

def prepare_formal_epc_transport(context,legacy_specs,root,approval,**trusted_extractors):
    from .epc_controller import EPC_FORMAL_RELEASE_ENABLED,controller_epc_plan
    require(EPC_FORMAL_RELEASE_ENABLED is True and EPC_TRANSPORT_ENABLED is True,"EPC_TRANSPORT_FEATURE_OFF")
    package=context["package"]
    require(package["schemaVersion"]=="1.1.0" and package["report"]["status"]=="published","EPC_TRANSPORT_FORMAL_CANDIDATE_REQUIRED")
    # This future production controller call remains blocked by controller's
    # explicit production approval/code-closure gate; preview approval cannot
    # authorize transport. A valid package is not authorization.
    prepared=controller_epc_plan(context,legacy_specs,root,approval,preview_only=False,**trusted_extractors)
    private=Path(root).resolve()/".research-verification"/package["company"]["slug"]
    require(private.resolve()==private,"EPC_TRANSPORT_PRIVATE_ROOT")
    return PreparedEpcTransport(prepared,sha256_canonical(context),private/"epc-exact-review-checkpoints")

def authenticated_epc_specs(context,prepared,*,primary,checkpoint_dir,prior_exact_manifest=None,prior_canonical_manifest=None):
    from .epc_controller import EPC_FORMAL_RELEASE_ENABLED
    require(EPC_FORMAL_RELEASE_ENABLED is True and EPC_TRANSPORT_ENABLED is True,"EPC_TRANSPORT_FEATURE_OFF")
    require(isinstance(prepared,PreparedEpcTransport),"EPC_TRUSTED_CONTROLLER_OBJECT_REQUIRED")
    require(primary is True and checkpoint_dir is not None and Path(checkpoint_dir).resolve()==prepared.checkpoint_dir,"EPC_TRANSPORT_PRIVATE_PRIMARY_CHECKPOINT")
    require(prior_exact_manifest is None and prior_canonical_manifest is None,"EPC_TRANSPORT_PRIOR_REUSE_NOT_ACTIVATED")
    package=context["package"];report=context.get("fullReport")
    require(package["schemaVersion"]=="1.1.0" and package["report"]["status"]=="published" and isinstance(report,Mapping) and isinstance(report.get("sha256"),str),"EPC_TRANSPORT_FORMAL_CONTEXT")
    receipt=prepared["receipt"];bind=prepared["binding"];specs=prepared["specs"]
    require(prepared.context_hash==sha256_canonical(context) and receipt["packageHash"]==sha256_canonical(package),"EPC_TRANSPORT_CONTEXT_HASH")
    require(prepared["status"]=="RAW_REPLAY_AND_PROMPT_PLAN_VERIFIED_NOT_MODEL_REVIEWED" and receipt["status"]=="RAW_REPLAY_VERIFIED_NOT_MODEL_REVIEWED" and prepared["signingAllowed"] is False,"EPC_TRANSPORT_RAW_REPLAY_REQUIRED")
    require(prepared["controllerCodeManifestHash"]==receipt["extractorCodeManifestHash"] and receipt["scopeHash"]==bind["epcScopeHash"] and receipt["receiptHash"]==bind["epcSourceReceiptHash"],"EPC_TRANSPORT_SOURCE_PROOF_BINDING")
    require(bool(specs),"EPC_TRANSPORT_EMPTY_PLAN")
    extras=[s.scope["epcUnitHash"] for s in specs if s.scope.get("epcUnitHash")]
    require(len(extras)==bind["epcUnitCount"] and len(set(extras))==len(extras),"EPC_TRANSPORT_TYPED_COVERAGE")
    from .codex_review import build_codex_transport_prompt
    for i,s in enumerate(specs,1):
        prompt=_build_prompt_from_batch_payload(s.context_payload)
        require(s.batch_id==f"batch-{i:03d}" and s.batch_index==i and s.total_batches==len(specs) and s.scope==s.context_payload["batch"]["scope"] and s.context_payload["header"]["epcFormalScope"]==bind and prompt==s.prompt and sha256_text(prompt)==s.prompt_sha256,"EPC_TRANSPORT_EXACT_PLAN_CHANGED")
        require(len(build_codex_transport_prompt(s,primary=True))<=MAX_PROMPT_CHARS,"EPC_TRANSPORT_ACTUAL_PROMPT_CAP")
    return specs
