
"""Codex-only primary reviewer for an official public report. Never invokes Agy."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import re
import subprocess

from .cli import run_review_command
from .codex_review import CODEX_MODEL, run_codex_review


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
