"""Trusted local-only EPC controller adapter. Feature deliberately disabled.
No external writes or model calls; approval comes from the private runner controller,
never a package field or author-supplied arbitrary path.
"""
from pathlib import Path
import importlib, json
from .epc_review_plan import require,sha,canonical
from .epc_formal_batches import plan_epc_after_raw_replay
from .locators import load_source_locators
from .hashing import sha256_canonical

# Do not change this until the v1.1 canonical/reader/D1 and signing gates are fully accepted.
EPC_FORMAL_RELEASE_ENABLED=False

def _assert_current_formal_approval(package,context,approval):
    # Package and context are bound by the cross-language research hash (which
    # normalizes integer-valued floats), as in epc_formal_approval and the ledger.
    # EPC envelope, plan and extractor manifest hashes retain their own encoding.
    require(package["report"]["status"]=="published" and package["report"]["visibility"]=="listed" and approval["mode"]=="FORMAL_INDEPENDENT_REVIEW_AUTHORIZED" and approval["packageHash"]==sha256_canonical(package) and approval["reportHash"]==context["fullReport"]["sha256"] and approval["reviewContextHash"]==sha256_canonical(context),"EPC_FORMAL_CONTROLLER_CURRENT_APPROVAL")

def controller_epc_plan(context,legacy_specs,root,approval,*,extractor_module="research_automation.official_epc_extract",composer_module="research_automation.epc_from_receipts",preview_only=False):
    """`approval` is an already authenticated controller record. Preview can exercise
    actual raw replay and prompt assembly, but is never a formal signing authorization.
    Production mode cannot be enabled via task/environment flags.
    """
    require(EPC_FORMAL_RELEASE_ENABLED or preview_only is True,"EPC_FORMAL_FEATURE_DISABLED")
    package=context["package"];slug=package["company"]["slug"];base=Path(root).resolve();private=(base/".research-verification"/slug).resolve()
    require(private.is_relative_to(base) and private==base/".research-verification"/slug,"EPC_PRIVATE_ROOT")
    require(isinstance(approval,dict) and approval.get("slug")==slug and approval.get("schemaVersion")=="1.1.0","EPC_CONTROLLER_IDENTITY")
    plan_path=private/"epc-approved-plan.json";require(plan_path.is_file() and plan_path.resolve()==plan_path,"EPC_APPROVED_PLAN_FILE")
    plan=json.loads(plan_path.read_bytes());require(sha(canonical(plan))==approval.get("approvedPlanHash"),"EPC_APPROVED_PLAN_HASH")
    # Approval pins all explicitly enumerated trusted code files. The controller
    # must include transitive parser/extractor modules and schema code; an empty
    # or incomplete list cannot become production evidence.
    manifest=approval.get("extractorCodeFiles");require(isinstance(manifest,dict) and len(manifest)>=2,"EPC_EXTRACTOR_CODE_MANIFEST_REQUIRED")
    for path,digest in manifest.items():
        q=Path(path);require(q.is_absolute() and q.resolve()==q and q.is_file() and sha(q.read_bytes())==digest,"EPC_EXTRACTOR_CODE_HASH_CHANGED")
    require(sha(canonical(manifest))==approval.get("extractorCodeManifestHash"),"EPC_EXTRACTOR_MANIFEST_HASH")
    specs=[importlib.util.find_spec(name) for name in (extractor_module,composer_module)]
    require(all(x and x.origin for x in specs),"EPC_EXTRACTOR_MODULE_NOT_FOUND")
    module_paths={str(Path(spec.origin).resolve()) for spec in specs}
    require(module_paths.issubset(manifest),"EPC_EXTRACTOR_MODULES_UNPINNED")
    extractor=importlib.import_module(extractor_module);composer=importlib.import_module(composer_module)
    require({str(Path(extractor.__file__).resolve()),str(Path(composer.__file__).resolve())}==module_paths,"EPC_EXTRACTOR_IMPORT_CHANGED")
    # Formal ready is blocked until the production controller can prove full
    # transitive closure and canonical release gate. Preview does not assert it.
    if preview_only is not True:
        from .epc_formal_approval import FormalEpcControllerApproval
        require(EPC_FORMAL_RELEASE_ENABLED is True and isinstance(approval,FormalEpcControllerApproval) and approval.trusted_root==private and approval["jobId"]==approval.expected_job_id,"EPC_FORMAL_CONTROLLER_UNAUTHENTICATED")
        _assert_current_formal_approval(package,context,approval)
        require(sha((private/"epc-formal-controller-approval.json").read_bytes())==approval.record_hash,"EPC_FORMAL_CONTROLLER_APPROVAL_CHANGED")
    from .epc_reader_context import is_reader_html,bind_reader_report
    rendered=base/"public"/"research"/"reports"/(slug+".html")
    reader_requested=bool(approval.get("readerProfileHash") or context.get("fullReport",{}).get("readerProfileHash"))
    if rendered.is_file() and is_reader_html(rendered.read_text(encoding="utf-8")):
        require(reader_requested and rendered.resolve()==rendered,"EPC_READER_CONTROLLER_EXACT_FILE")
        sections,report=bind_reader_report(package,rendered.read_bytes(),expected_reader_profile_hash=approval.get("readerProfileHash"),expected_report_hash=approval.get("reportHash"))
        require(context["reportSections"]==sections and context["fullReport"]==report,"EPC_READER_CONTROLLER_EXACT_SCOPE")
    else:
        require(not reader_requested,"EPC_READER_CONTROLLER_WRONG_RENDERER")
    sources={s["id"]:s for s in package["sources"] if s.get("evidenceClass")=="official"}
    locators,_,error=load_source_locators(base,slug,{s["id"] for s in package["sources"]});require(not error,"EPC_SOURCE_LOCATOR_INVALID")
    registry={sid:{"path":locators[sid]["resolvedPath"],"rawSha256":locators[sid]["sha256"],"url":s["url"]} for sid,s in sources.items() if sid in locators}
    api={"extract":extractor.extract,"extract_pipeline":extractor.extract_pipeline,"extract_comparison_snapshot":extractor.extract_comparison_snapshot,"compose":composer.compose}
    result=plan_epc_after_raw_replay(context,legacy_specs,registry,plan,expected_plan_hash=approval["approvedPlanHash"],extractor_api=api,trusted_code_manifest_hash=approval["extractorCodeManifestHash"],enabled=True,consolidate_privacy=True)
    result["controllerCodeManifestHash"]=approval["extractorCodeManifestHash"]
    return result
