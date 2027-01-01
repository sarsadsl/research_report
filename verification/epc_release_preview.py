"""Read-only version-aware EPC release PREVIEW entry point.
Runs the real legacy financial verifier, v1.1 strict schema, original-source scope,
trusted plan replay and deterministic formal prompt planner. No model/sign/D1.
"""
import argparse,json
from pathlib import Path
from .validator import validate_research_package
from .evidence import inspect_sources_and_evidence
from .cli import _build_source_evidence_for_gemini,_build_report_sections_context
from .generic_review_context import prepare_generic_citations
from .gemini_review import split_review_context_into_batches
from .epc_controller import controller_epc_plan, EPC_FORMAL_RELEASE_ENABLED
from .epc_review_plan import require,sha,canonical

def preview_release(slug,root,approval,broker_root,*,extractor_module="research_automation.official_epc_extract",composer_module="research_automation.epc_from_receipts"):
    base=Path(root).resolve();require(base.name.endswith("TEST-ONLY"),"EPC_PREVIEW_ISOLATED_ROOT_REQUIRED")
    require(EPC_FORMAL_RELEASE_ENABLED is False,"EPC_PREVIEW_MUST_NOT_RUN_WITH_LIVE_FEATURE")
    det=validate_research_package(slug,base,epc_preview=True,epc_broker_root=broker_root,epc_preview_reader_profile_hash=approval.get("readerProfileHash"))
    require(det.get("publicationAllowed") is False,"EPC_PREVIEW_SCHEMA_ROUTE_INVALID")
    summary={"status":"BLOCKED","schemaVersion":"1.1.0","slug":slug,"deterministicStatus":det.get("status"),"deterministicCounts":det.get("counts"),"blockedIds":det.get("blockedIds"),"notVerifiedIds":det.get("notVerifiedIds"),"packageHash":det.get("packageHash"),"policyHash":det.get("policyHash"),"epcPreviewCodeHash":det.get("epcPreviewCodeHash"),"verifierCodeHash":det.get("verifierCodeHash"),"modelInvoked":False,"signingAllowed":False,"publicationAllowed":False}
    if det.get("status")!="PASS":return summary
    path=base/"research"/slug/"research-package.json";package=json.loads(path.read_bytes());require(package["schemaVersion"]=="1.1.0" and package["report"]["status"]=="draft" and package["report"]["visibility"]=="unlisted","EPC_PREVIEW_CANDIDATE_IDENTITY")
    ev=inspect_sources_and_evidence(package,root_dir=base,slug=slug);entries,restricted,unavailable=_build_source_evidence_for_gemini(package,ev);require(not restricted and not unavailable,"EPC_PREVIEW_SOURCE_UNAVAILABLE")
    sections,full_report,report_text=_build_report_sections_context(package,base,slug);require(full_report and report_text,"EPC_PREVIEW_RENDERED_REPORT_MISSING")
    from .epc_reader_context import is_reader_html,bind_reader_report
    if is_reader_html(report_text):
        require(approval.get("readerProfileHash") and approval.get("reportHash"),"EPC_READER_PREVIEW_EXACT_APPROVAL_REQUIRED")
        sections,full_report=bind_reader_report(package,report_text.encode("utf-8"),expected_reader_profile_hash=approval["readerProfileHash"],expected_report_hash=approval["reportHash"])
    else:
        require(not approval.get("readerProfileHash"),"EPC_READER_PREVIEW_WRONG_RENDERER")
    checks={k:det.get(k) for k in ("status","ok","counts","blockedIds","notVerifiedIds","advisoryNotVerifiedIds","missingRequiredSources","checks")}
    context={"company":package["company"],"package":package,"deterministicChecks":checks,"reportSections":sections,"sourceEvidence":entries,"fullReport":full_report,"reportText":report_text}
    context=prepare_generic_citations(context,base,epc_broker_root=broker_root)
    if det.get("epcBrokerCoverageProofHash"):context["_epcBrokerCoverageProofHash"]=det["epcBrokerCoverageProofHash"]
    legacy=split_review_context_into_batches(context,couple_claims_to_sources=True,max_prompt_chars=23000)
    result=controller_epc_plan(context,legacy,base,approval,extractor_module=extractor_module,composer_module=composer_module,preview_only=True);specs=result["specs"]
    summary.update({"status":"DETERMINISTIC_AND_SOURCE_SCOPE_PREVIEW_READY_NOT_INDEPENDENTLY_REVIEWED","reportHash":full_report["sha256"],"rawReplayCount":result["receipt"]["rawReplayCount"],"binding":result["binding"],"legacyBatches":len(specs)-result["binding"]["epcUnitCount"],"totalBatches":len(specs),"maxPromptChars":max(s.prompt_char_length for s in specs),"promptHashes":[s.prompt_sha256 for s in specs],"contextHash":sha(canonical(context)),"formalReviewAllowed":False})
    from .codex_review import build_codex_transport_prompt
    from .gemini_review import MAX_PROMPT_CHARS
    summary["maxActualTransportPromptChars"]=max(len(build_codex_transport_prompt(s,primary=True)) for s in specs)
    require(summary["maxActualTransportPromptChars"]<=MAX_PROMPT_CHARS,"EPC_PREVIEW_ACTUAL_TRANSPORT_CAP")
    from .epc_packing_preview import diagnose_lossless_packing
    summary["losslessPackingDiagnostic"]=diagnose_lossless_packing(specs,legacy_source_only=True)
    return summary

def main():
    parser=argparse.ArgumentParser();parser.add_argument("slug");parser.add_argument("--root",required=True);parser.add_argument("--approval",required=True);parser.add_argument("--broker-root",required=True);parser.add_argument("--epc-preview",action="store_true");args=parser.parse_args();require(args.epc_preview,"EPC_PREVIEW_EXPLICIT_FLAG_REQUIRED")
    result=preview_release(args.slug,args.root,json.loads(Path(args.approval).read_bytes()),args.broker_root);print(json.dumps(result,ensure_ascii=False));return 0 if result["status"].startswith("DETERMINISTIC_AND_SOURCE_SCOPE_PREVIEW_READY") else 1
if __name__=="__main__":raise SystemExit(main())
