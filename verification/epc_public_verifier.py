"""Versioned public deterministic verification entry point for signed EPC.
No private authorization, evidence export, model or signing. Feature OFF.
"""
import argparse,json
from pathlib import Path
from .validator import validate_research_package
from .epc_controller import EPC_FORMAL_RELEASE_ENABLED
def main():
 p=argparse.ArgumentParser();p.add_argument("slug");p.add_argument("--root",default=".");a=p.parse_args()
 if not EPC_FORMAL_RELEASE_ENABLED:
  print(json.dumps({"status":"BLOCKED","reason":"EPC_PUBLIC_VERIFY_FEATURE_OFF","ok":False}));return 1
 result=validate_research_package(a.slug,Path(a.root),epc_public_verify=True)
 print(json.dumps(result,ensure_ascii=False))
 return 0 if result.get("status")=="PASS" else 1
if __name__=="__main__":raise SystemExit(main())
