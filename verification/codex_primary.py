
"""Codex-only primary reviewer for an official public report. Never invokes Agy."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import re
import subprocess

from .cli import run_review_command
from .gemini_review import GeminiReviewError
from .hashing import sha256_canonical, sha256_text
from .codex_review import CODEX_MODEL, run_codex_review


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


def _prepare_cited_public_evidence(slug, context):
    if slug != "mpi-6223" or sha256_canonical(context["package"]) != _MPI_PACKAGE:
        return context  # unchanged 'full evidence' behavior for all other versions
    entries = context["sourceEvidence"]
    def invalid():
        return GeminiReviewError("Pinned public page evidence is missing, changed, or cannot be located",
                                 code="PUBLIC_PAGE_EVIDENCE_INVALID")
    if len(entries) != len(_MPI_PAGES) or {x["id"] for x in entries} != set(_MPI_PAGES):
        raise invalid()
    scoped = []
    for row in entries:
        digest, page_numbers = _MPI_PAGES[row["id"]]
        raw = row.get("excerpt")
        if (row.get("restricted") is not False or row.get("available") is not True or
                row.get("evidenceClass") != "official" or row.get("fileSha256") != digest or
                not isinstance(raw, str) or not raw.strip() or sha256_text(raw) != row.get("textSha256")):
            raise invalid()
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
    return {**context,"sourceEvidence":scoped,
            "_privateReferenceReviewBound":True,
            "_mandatoryCollectionEvidence":{"dashboard":["official-monthly-tpex","mpi-2026q3","mpi-2026q3-ir"],
                                            "report":["official-monthly-tpex","mpi-2026q3"],
                                            "thesis":["official-monthly-tpex","mpi-2026q3"],
                                            "earningsQuality.2025Q3":["mpi-2025q3-original"]}}


def run_public_codex_primary(slug, *, root=".", model=CODEX_MODEL, evidence_dir=None, output_path=None, runner=None):
    path = Path(root).resolve()
    guard = ("import{readFileSync}from'node:fs';"
             "import{assertPublicResearch,assertNoVerifierMaterial}from'./scripts/public-evidence-guard.mjs';"
             "assertPublicResearch(JSON.parse(readFileSync(process.argv[1],'utf8')));assertNoVerifierMaterial(readFileSync(process.argv[2],'utf8'),'reviewed public HTML');")
    if not isinstance(slug,str) or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*",slug):
        return 1, {"status":"BLOCKED","reason":"Invalid report slug","modelInvoked":False}
    try:
        check = subprocess.run(["node","--input-type=module","-e",guard,str(path/"research"/slug/"research-package.json"), str(path/"public/research/reports"/(slug+".html"))],
                               cwd=path,capture_output=True,timeout=30)
    except (OSError,subprocess.TimeoutExpired):
        return 1, {"status":"BLOCKED","reason":"Public-source guard unavailable","modelInvoked":False}
    if check.returncode:
        return 1, {"status":"BLOCKED","reason":"Public-source verification failed","modelInvoked":False}
    def review(context, **unused):
        context = _prepare_cited_public_evidence(slug, context)
        return run_codex_review(context,model=model,runner=runner,primary=True,timeout_seconds=240)
    return run_review_command(slug, root_dir=path, evidence_dir=evidence_dir,
                              output_path=output_path or f".research-verification/{slug}/codex-primary-review.json",
                              gemini_reviewer=review,allow_private_source_review=False)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("slug")
    parser.add_argument("--root",default=".")
    parser.add_argument("--model",default=CODEX_MODEL)
    parser.add_argument("--evidence-dir")
    parser.add_argument("--output",help="Ignored local review record path")
    args=parser.parse_args()
    code,status=run_public_codex_primary(args.slug,root=args.root,model=args.model,evidence_dir=args.evidence_dir,output_path=args.output)
    print(json.dumps(status,ensure_ascii=False))
    return code

if __name__=="__main__":
    raise SystemExit(main())
