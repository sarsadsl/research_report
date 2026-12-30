
"""Codex-only primary reviewer for an official public report. Never invokes Agy."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import re
import subprocess
import hashlib
import tempfile

from .cli import run_review_command
from .gemini_review import GeminiReviewError
from .hashing import sha256_canonical, sha256_text
from .codex_review import CODEX_MODEL, run_codex_review, _get_executable


# Reviewed evidence windows for this exact canonical package only. These are
# physical PDF pages: consolidated income statement, notes, and basic EPS.
_MPI_PACKAGE = "ccbe9a8d803aff84406d589b98d968864317912fa12aaa5e5dec924c166da9b3"
_MPI_PAGES = {
    'mpi-probes-esg': ('d0edec235447af7420cecd3afa7eee004b61ea345d3554094cfea2783c660fbe', (15, 55, 56, 57)),
    'mpi-siph': ('8d39120c5a29e7796ee5c494a476e94d8297a36cf60ad2ec65a489f099c37e6c', ()),
    'mpi-audit': ('b159ec38a142573129c976ccb07cc5e3868731cdf91c1c7df02c54e29ae4344a', ()),
    'mpi-history': ('046521b6161a4bdefb6651670faacd9d76658751883386563f145dbd26485deb', ()),
    'mpi-2026q3-ir': ('15b8c0a5e031c4be55453b1459c6a082988018c4de41a223aeada8d22359447d', (1,)),
    "mpi-2024fy": ("d17edd46c2fa4e76aa06274d72af456760f8ec9171f07f383d64ed654ed2d4b0",(12,53,56)),
    "mpi-2025fy": ("e9d0a6ec7e455ca973d078827e1d9065169355cd1cb653b02a64ac4cae0e36c1",(12,57,61)),
    "mpi-2026q1": ("0d39ce5657f0ab825dc59d7d7acabdf40b6bf6eb9ca9c327173984d60f7fdeaa",(8,52,54,55)),
    "mpi-2026q2": ("cfd86c5ae1061b0406c87c95b63ff4e3fe9b0fb53ae95a9f857e41c88f57d265",(8,52,54)),
    "mpi-2026q3": ("1a6ebabb1c93ee7882c4ae36734f001f8363c4af6d96964595a09f871ed1a3ed",(8,53,55)),
    "mpi-2025q4-deck": ("a577ada326511a70b28c4a2391729c18c697ace0b3609f9c5e70e15588f8554a",(2,)),
    'mpi-2025q1-original': ('fe4f05212c810f148ef2dbc95d58018f1904faac29cf0f532281410249155a5a', (51,)),
    'mpi-2025q3-original': ('d2e49cf28244cedd5bb7baadbd0be9b553281976409b864c407f68867b45c154', (8, 50, 51)),
    "official-monthly-tpex": ("12b7efa9f46227a2ae0a8f3027b6ca538cbdbd6105298b4c41b2414e6a92780d",()),
}


_DELTA_PACKAGE = "f89010ff06acdaa88a0fc7a10f5e7659f3a8659958d261bb8f7060cb2c147545"
_DELTA_PAGES = {
    'delta-2026m01': ('ca6bdd3815c9e0e54fadf37c6f5d65a76d5452390fb22e604b8572cdd0149d30', (1,)),
    'delta-2026m02': ('a9af9998de69b1e953390392213c19c2028218ba0a15c46fbcb2180c2ff95ac7', (1,)),
    'delta-2026m03': ('42032a32f67a20588af41f536c383d8a1edc0f2bdcd2ef0b89152f25ff1b4530', (1,)),
    'delta-2026m04': ('0ae4f1281445bee90db8a5f03742e053011d8ad547feb2be0ddd29550595b165', (1,)),
    'delta-2026m05': ('d7fdd98f47f41b50965c16b093acdf0ffb4d96365afca401240e7220cfdcc358', (1,)),
    'delta-2026m06': ('09ab3ca95a0a5f9903e419abf6dfb067a8ff685734974dcf76c85375725d0018', (1,)),
    'delta-2026m07': ('de3532daebb27c485f978b4c321c7481b3584edf0608ce7002ddb87a8035bdfb', (1,)),
    'delta-2026m08': ('60c9dafd9369e44ab3e7c93cacf8c38f29e88fa106f66babdd998f4da9b00334', (1,)),
    'delta-2026m09': ('da167865024d2529ef533e1aed99c2237dbe8e0c0d956ced103c23a525bd1113', (1,)),
    'delta-2026m10': ('3ff7fbaaac520ac0c1770bcd8336efb511aaf2b1dbe2647a7bc08b2588ce8a32', (1,)),
    'delta-2026m11': ('3a0ad69f323dc6e8a771e0d50dc1ac4824e7198d7295fb77667ddffebf480bdc', (1,)),
    'delta-official-2024fy': ('fd4de597dc9d255fd27daa85e27d7123dba0211e5e3dc30c3128636717dbf555', (10, 80)),
    'delta-official-2025fy': ('c2e8b47cccbc5188376e635791b1f42a68f996290fcce104d669cf799b5ee006', (10, 11, 85)),
    'delta-official-2025q3-comparative': ('6fa55a5bb4bc50071cebd6ab131e727653fa379067a42a6621475dc4b8d02b5b', (9, 10, 61)),
    'delta-official-2026q1': ('76a54e006d5646acb282cbb4902e94a0faa9a74de08f119577348a14d9502186', (7, 8, 58)),
    'delta-official-2026q2': ('838b88e3b21639a122a4cdd88d87fe1bb3b185592d603184d65e5a955402ed08', (9, 10, 61)),
    'delta-official-2026q3': ('44cd29062fb7c9ca054f9f2943b0ef351d3c55dca2eaf45ff40f91920b985628', (9, 10, 64, 65, 8)),
    'delta-official-q4-deck': ('fd6781cec4f6ca72964fdc25c05b0adcb0df489e19cbaba4290984be3e50765d', (4, 10)),
    'delta-q3-issuer-release': ('71bf7fdeb362e4aaec5088138a51bc0906d44d76baaebc0333bbe1ae6f559994', ()),
}

def _prepare_cited_public_evidence(slug, context):
    key=sha256_canonical(context["package"])
    delta=slug=="delta-2308" and key==_DELTA_PACKAGE
    mpi=slug=="mpi-6223" and key==_MPI_PACKAGE
    if not delta and not mpi:
        return context  # unchanged 'full evidence' behavior for all other versions
    selection=_DELTA_PAGES if delta else _MPI_PAGES
    entries = context["sourceEvidence"]
    def invalid():
        return GeminiReviewError("Pinned public page evidence is missing, changed, or cannot be located",
                                 code="PUBLIC_PAGE_EVIDENCE_INVALID")
    if len(entries) != len(selection) or {x["id"] for x in entries} != set(selection):
        raise invalid()
    scoped = []
    pretax_pages = {}
    for row in entries:
        digest, page_numbers = selection[row["id"]]
        raw = row.get("excerpt")
        if (row.get("restricted") is not False or row.get("available") is not True or
                row.get("evidenceClass") != "official" or row.get("fileSha256") != digest or
                not isinstance(raw, str) or not raw.strip() or sha256_text(raw) != row.get("textSha256")):
            raise invalid()
        if delta and row["id"]=="delta-q3-issuer-release":
            lines=[line.strip() for line in raw.splitlines() if line.strip()]
            starts=[i for i,line in enumerate(lines) if
                    "The consolidated sales revenues were NT$197,059 million" in line and len(line)<500]
            if len(starts)!=1:
                raise invalid()
            i=starts[0]
            excerpt="\n".join(lines[max(0,i-1):i+7])
            if len(excerpt)>1600 or not all(token in excerpt for token in ("23,495","9.04","attributable to owners of parent company")):
                raise invalid()
            scoped.append({**row,"excerpt":excerpt,"citedExcerptSha256":sha256_text(excerpt),"coverage":"cited_public_issuer_release"})
            continue
        if not page_numbers:
            scoped.append(row)
            continue
        # Parse the exact page markers added by the existing PDF extractor.
        parts = re.split(r"(?m)^\[Page ([0-9]+)\]\n", raw)
        identified = [int(x) for x in parts[1::2]]
        pages = dict(zip(identified,parts[2::2]))
        if identified != list(range(1,len(identified)+1)) or any(not pages.get(n,"").strip() for n in page_numbers):
            raise invalid()
        excerpt = "Cited original PDF pages only. Missing evidence is unverified; do not infer.\n"
        if delta and row["id"] in {"delta-official-2024fy","delta-official-2026q1",
                                   "delta-official-2026q2","delta-official-2026q3"}:
            n=page_numbers[0]
            statement=f"[Page {n}]\n"+pages[n].strip()
            pretax_pages[row["id"]]={**row,"excerpt":statement,"citedPdfPages":[n],
                "citedExcerptSha256":sha256_text(statement),"coverage":"cited_pretax_statement_page"}
        # For the pinned Delta revision only, keep statement units, headers,
        # attributable profit and EPS intact; skip the unrelated OCI tables and
        # the text BEFORE the EPS note. No values are rewritten or synthesized.
        if delta and row["id"].startswith("delta-official-20"):
            for n in page_numbers[1:]:
                lines=pages[n].strip().splitlines()
                if row["id"]=="delta-official-2026q3" and n==8:
                    compact=[line for line in lines if re.match(r"^\s*(?:31XX|36XX|3XXX)\s",line)]
                    if not any("318,197,309" in line and "歸屬於母公司業主" in line for line in compact):
                        raise invalid()
                    pages[n]="\n".join(lines[:16]+["[Other balance-sheet rows omitted]"]+compact)
                    continue
                continuation=next((i for i,line in enumerate(lines) if re.match(
                    r"^\s*(?:Profit attributable to:|淨利歸屬於[：:])",line)),None)
                note=next((i for i,line in enumerate(lines) if re.match(
                    r"^\s*\((?:28|29|二十八|二十九)\s*\)\s*(?:Earnings per share|每股盈餘)",line)),None)
                if continuation is not None and continuation>14:
                    pages[n]="\n".join(lines[:14]+["[Unrelated other comprehensive income lines omitted]"]+lines[continuation:])
                elif note is not None and note>0:
                    pages[n]="[Text before cited EPS note omitted]\n"+"\n".join(lines[note:])
        excerpt += "\n\n".join(f"[Page {n}]\n{pages[n].strip()}" for n in page_numbers)
        if row["id"] == "mpi-2026q2":
            excerpt += ("\nPhysical p52 column key in source order (NTD thousands): "
                        "ROC 115 Apr-Jun=2026 Q2 | ROC 114 Apr-Jun=2025 Q2 | "
                        "ROC 115 Jan-Jun=2026 first half | ROC 114 Jan-Jun=2025 first half. "
                        "Transcribed FVPL row: -3595,29614,-3914,5114; "
                        "FX row: 59553,-364864,187265,-298605.\n")
        if row["id"] == "mpi-2025q3-original":
            excerpt += ("\nPeriod key for physical pp8,50,51: ROC 114 Jul-Sep = 2025 Q3 "
                        "(the first period column); ROC 113 Jul-Sep = 2024 Q3. "
                        "NTD thousands, original p8: 7020 140923; 7050 -26990; 7100 17990; "
                        "7110 5101; 7130 7000; 7190 12917; 7000 total 156941. "
                        "P50 FVPL 38743 and FX 113840 are components of 7020, not additional lines. "
                        "The tax note is aggregate, not a line-item attribution.\n")
        scoped.append({**row,"excerpt":excerpt,"citedPdfPages":list(page_numbers),
                       "citedExcerptSha256":sha256_text(excerpt),"coverage":"cited_pdf_pages"})
    if delta:
        return {**context,"sourceEvidence":scoped,"_privateReferenceReviewBound":True,
                "_isolatedClaimEvidence":{"delta-claim-quality":pretax_pages},
                "_isolatedL2Evidence":pretax_pages,
                "_mandatoryCollectionEvidence":{"report":["delta-2026m11","delta-q3-issuer-release"],
                                               "thesis":["delta-q3-issuer-release","delta-2026m11"],
                                               "claims.delta-claim-quality":["delta-official-2024fy","delta-official-2026q1",
                                                         "delta-official-2026q2","delta-official-2026q3"],
                                               "dashboard":["delta-2026m11","delta-q3-issuer-release"]}}
    return {**context,"sourceEvidence":scoped,
            "_privateReferenceReviewBound":True,
            "_mandatoryCollectionEvidence":{"dashboard":["official-monthly-tpex","mpi-2026q3","mpi-2026q3-ir"],
                                            "report":["official-monthly-tpex","mpi-2026q3"],
                                            "thesis":["official-monthly-tpex","mpi-2026q3"],
                                            "earningsQuality.2025Q3":["mpi-2025q3-original"]}}


def run_public_codex_primary(slug, *, root=".", model=CODEX_MODEL, evidence_dir=None, output_path=None, runner=None, max_new_calls=None):
    path = Path(root).resolve()
    guard = ("import{readFileSync}from'node:fs';"
             "import{assertPublicResearch,assertNoVerifierMaterial}from'./scripts/public-evidence-guard.mjs';"
             "assertPublicResearch(JSON.parse(readFileSync(process.argv[1],'utf8')));assertNoVerifierMaterial(readFileSync(process.argv[2],'utf8'),'reviewed public HTML');")
    if not isinstance(slug,str) or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*",slug):
        return 1, {"status":"BLOCKED","reason":"Invalid report slug","modelInvoked":False}
    try:
        candidate_schema=json.loads((path/"research"/slug/"research-package.json").read_bytes()).get("schemaVersion")
    except (OSError,ValueError,TypeError,AttributeError):candidate_schema=None
    if candidate_schema=="1.1.0":
        from .epc_controller import EPC_FORMAL_RELEASE_ENABLED
        return 1,{"status":"BLOCKED","reason":"EPC_PRIMARY_FEATURE_OFF" if not EPC_FORMAL_RELEASE_ENABLED else "EPC_PRIMARY_TRUSTED_PRODUCTION_CONTROLLER_NOT_ACTIVATED","modelInvoked":False}
    try:
        check = subprocess.run(["node","--input-type=module","-e",guard,str(path/"research"/slug/"research-package.json"), str(path/"public/research/reports"/(slug+".html"))],
                               cwd=path,capture_output=True,timeout=30)
    except (OSError,subprocess.TimeoutExpired):
        return 1, {"status":"BLOCKED","reason":"Public-source guard unavailable","modelInvoked":False}
    if check.returncode:
        return 1, {"status":"BLOCKED","reason":"Public-source verification failed","modelInvoked":False}
    # Exact review checkpoints stay in the ignored, same-worktree private area.
    checkpoint = path / ".research-verification" / slug / "exact-review-checkpoints"
    if checkpoint.resolve() != checkpoint or checkpoint.is_symlink():
        return 1, {"status":"BLOCKED","reason":"Private checkpoint path invalid","modelInvoked":False}
    def review(context, **unused):
        if context.get('package',{}).get('dashboard',{}).get('brokerStudy'):
            from .generic_review_context import prepare_generic_citations
            context=prepare_generic_citations(context,path)
        if slug=="emc-2383":
            from .emc_review_context import prepare_emc_citations
            context = prepare_emc_citations(context)
        elif slug=="liteon-2301":
            from .liteon_review_context import prepare_liteon_citations
            context = prepare_liteon_citations(context,path)
        elif slug=="lk-6139":
            from .lk_review_context import prepare_lk_citations
            context=prepare_lk_citations(context,path)
        else:
            context = _prepare_cited_public_evidence(slug, context)
        return run_codex_review(context,model=model,runner=runner,primary=True,timeout_seconds=240,
                                checkpoint_dir=checkpoint, max_new_calls=max_new_calls,
                                prior_exact_manifest=checkpoint.parent/"prior-exact-review.json" if (checkpoint.parent/"prior-exact-review.json").is_file() else None,
                                primary_transport_attempts=4 if (slug=="liteon-2301" or (slug=="delta-2308" and
                                sha256_canonical(context["package"])==_DELTA_PACKAGE)) else 2)
    return run_review_command(slug, root_dir=path, evidence_dir=evidence_dir,
                              output_path=output_path or f".research-verification/{slug}/codex-primary-review.json",
                              gemini_reviewer=review,allow_private_source_review=False)


def compare_final_replay(original, replay):
    """Only the exact final current review may be signed. Never trust a replay flag."""
    def require(condition):
        if not condition:
            raise ValueError("Final exact review proof mismatch")
    require(original.get("reviewProvider")==replay.get("reviewProvider")=="codex-primary")
    require(original.get("model")==replay.get("model")==CODEX_MODEL)
    require(original.get("status") in ("PASS","PASS_WITH_P2") and original.get("ok") is True)
    stable=("schemaVersion","policyVersion","slug","status","ok","deterministicStatus",
            "model","modelInvoked","reviewProvider","assuranceLevel","reviewerVersion",
            "reviewedReportHash","fallbackReason","agyVersion","reviewFailureCode",
            "hashes","promptSha256","responseSha256","findingSummary","findings","p3Notes",
            "blockedReasons","restrictedSourceIds","unavailableSourceIds","sourceEvidenceSummary","batches",
            "priorExactManifestSha256","routeTelemetrySummary")
    require(all(original.get(k)==replay.get(k) for k in stable))
    require(original.get("deterministicStatus")=="PASS" and original.get("modelInvoked") is True)
    a,b=original.get("reviewExecution",{}),replay.get("reviewExecution",{})
    n=a.get("plannedBatches")
    require(type(n) is int and n>0)
    for x in (a,b):
        require(all(type(x.get(k)) is int and x[k]>=0 for k in
            ("plannedBatches","completedBatches","incompleteBatches","unattemptedBatches",
             "newTransportCalls","replayedExactBatches","replayedPriorRevisionBatches")))
        require(x["plannedBatches"]==x["completedBatches"]==n and
                x["incompleteBatches"]==x["unattemptedBatches"]==0)
    require(len(original.get("batches",[]))==n and b["newTransportCalls"]==0 and
            b["replayedExactBatches"]==n and b["replayedPriorRevisionBatches"]<=n and
            a["replayedPriorRevisionBatches"]==b["replayedPriorRevisionBatches"])
    require(a["newTransportCalls"]+a["replayedExactBatches"]>=n and a["replayedPriorRevisionBatches"]<=a["replayedExactBatches"])
    require(all(x["batchId"]==f"batch-{i:03d}" and x["batchIndex"]==i and
                x["totalBatches"]==n and x["wrapperStatus"]=="CODEX_SUCCESS"
                for i,x in enumerate(original["batches"],1)))
    require(bool(original.get("priorExactManifestSha256")) or a["replayedPriorRevisionBatches"]==0)
    return n


def revalidate_final_review(slug,*,root,review_path,evidence_dir=None):
    """Rebuild the actual current private review plan and replay every authenticated receipt.
    A transport runner independently prohibits EVERY inference call, even on programmer error.
    """
    path=Path(root).resolve()
    private=path/".research-verification"/slug
    if isinstance(slug,str) and re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*",slug):
        try:version=json.loads((path/"research"/slug/"research-package.json").read_bytes()).get("schemaVersion")
        except (OSError,ValueError,TypeError,AttributeError):version=None
        if version=="1.1.0":
            from .epc_controller import EPC_FORMAL_RELEASE_ENABLED
            raise ValueError("EPC_SIGNER_REPLAY_FEATURE_OFF" if not EPC_FORMAL_RELEASE_ENABLED else "EPC_SIGNER_REPLAY_TRUSTED_CONTROLLER_NOT_ACTIVATED")
    review=Path(review_path)
    if not review.is_absolute(): review=path/review
    if not review.is_relative_to(private) or review.resolve()!=review or not review.is_file():
        raise ValueError("Private review record path invalid")
    raw=review.read_bytes(); original=json.loads(raw)
    before=private/"prior-exact-review.json"
    manifest_sha=hashlib.sha256(before.read_bytes()).hexdigest() if before.is_file() else None
    if original.get("priorExactManifestSha256")!=manifest_sha:
        raise ValueError("Private prior manifest hash mismatch")
    def version_only(args,**kwargs):
        if args[1:]!=["--version"]:
            raise ValueError("Inference forbidden during final signing")
        executable=_get_executable("codex",kwargs["env"],None)
        return subprocess.run([executable,"--version"],**kwargs)
    with tempfile.TemporaryDirectory(prefix="signer-replay-",dir=private) as temp:
        out=Path(temp)/"replay.json"
        code,status=run_public_codex_primary(slug,root=path,model=CODEX_MODEL,
            evidence_dir=evidence_dir,output_path=out,runner=version_only,max_new_calls=0)
        if code or not out.is_file() or status.get("ok") is not True:
            raise ValueError("Final full exact review replay blocked")
        replay=json.loads(out.read_bytes())
        n=compare_final_replay(original,replay)
    if review.read_bytes()!=raw or (hashlib.sha256(before.read_bytes()).hexdigest() if before.is_file() else None)!=manifest_sha:
        raise ValueError("Private signer input changed")
    return {"ok":True,"reviewRecordHash":hashlib.sha256(raw).hexdigest(),"completedBatches":n,
            "newTransportCalls":0}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("slug")
    parser.add_argument("--root",default=".")
    parser.add_argument("--model",default=CODEX_MODEL)
    parser.add_argument("--evidence-dir")
    parser.add_argument("--output",help="Ignored local review record path")
    parser.add_argument("--max-new-calls",type=int,help="Maximum new transport calls; 0 requires exact private batch replay only")
    parser.add_argument("--revalidate-review",help="Signer-only full exact replay; no inference")
    args=parser.parse_args()
    if args.revalidate_review:
        try:
            result=revalidate_final_review(args.slug,root=args.root,review_path=args.revalidate_review,evidence_dir=args.evidence_dir)
            print(json.dumps(result));return 0
        except (ValueError,KeyError,TypeError,OSError,RuntimeError):
            print(json.dumps({"ok":False,"reason":"FINAL_EXACT_REVIEW_PROOF_FAILED"}));return 1
    code,status=run_public_codex_primary(args.slug,root=args.root,model=args.model,evidence_dir=args.evidence_dir,output_path=args.output,max_new_calls=args.max_new_calls)
    print(json.dumps(status,ensure_ascii=False))
    return code

if __name__=="__main__":
    raise SystemExit(main())
