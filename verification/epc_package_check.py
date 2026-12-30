"""Strict full V1.1 schema/domain precheck for version-aware build/generate.
Not raw evidence validation, formal review approval or release authorization."""
import argparse,json
from pathlib import Path
from .epc_schema_v11 import validate_package
from .epc_controller import EPC_FORMAL_RELEASE_ENABLED
def main():
 p=argparse.ArgumentParser();p.add_argument("package");a=p.parse_args()
 if not EPC_FORMAL_RELEASE_ENABLED:
  print(json.dumps({"ok":False,"errors":["EPC_PACKAGE_BUILD_FEATURE_OFF"]}));return 1
 doc=json.loads(Path(a.package).read_bytes())
 if doc.get("schemaVersion")!="1.1.0" or doc.get("report",{}).get("status")!="published" or doc.get("report",{}).get("visibility")!="public":
  print(json.dumps({"ok":False,"errors":["EPC_FORMAL_BUILD_CANDIDATE_REQUIRED"]}));return 1
 errors=validate_package(doc);print(json.dumps({"ok":not errors,"errors":errors}));return int(bool(errors))
if __name__=="__main__":raise SystemExit(main())
