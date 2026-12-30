"""Deterministic preview-only schema/semantic checks. Does not verify raw receipts or authorize publication."""
import argparse, json, pathlib
from .epc_schema_v11 import validate_package

def validate_preview(pkg, enabled=False):
    if not enabled or pkg.get("schemaVersion")!="1.1.0":
        raise ValueError("EPC_V11_PREVIEW_DISABLED_OR_UNKNOWN")
    report=pkg.get("report",{})
    if report.get("status")!="draft" or report.get("visibility")!="unlisted":
        raise ValueError("EPC_V11_DRAFT_ONLY")
    errors=validate_package(pkg)
    if errors: raise ValueError("EPC_V11_SCHEMA_SEMANTIC:"+",".join(errors))
    if not pkg.get("epcContractRealization") or not any(p.get("profileId")=="cleanroom_epc" and p.get("role")=="primary" for p in pkg.get("industryProfiles",[])):
        raise ValueError("EPC_V11_PRIMARY_PROFILE_REQUIRED")
    return {"schemaVersion":"1.1.0","status":"PREVIEW_VALIDATED","sourceEvidenceVerified":False,"signingAllowed":False,"publicationAllowed":False}

def main():
    p=argparse.ArgumentParser(); p.add_argument("package",type=pathlib.Path);p.add_argument("--epc-preview",action="store_true");args=p.parse_args()
    print(json.dumps(validate_preview(json.loads(args.package.read_bytes()),args.epc_preview)))
if __name__=="__main__":main()
