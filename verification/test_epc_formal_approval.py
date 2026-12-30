import unittest,json,tempfile
from pathlib import Path
from .epc_formal_approval import verify_formal_approval_record,load_formal_controller_approval
from .epc_review_plan import canonical,sha
from .hashing import sha256_canonical

class FormalApprovalTests(unittest.TestCase):
 def test_exact_private_ledger_closure_no_self_approval(self):
  from copy import deepcopy
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp).resolve();paths=[root/"extractor.py",root/"composer.py"]
   for p in paths:p.write_text("# synthetic test module\n",encoding="utf-8")
   code={str(p):sha(p.read_bytes()) for p in paths}
   context={"package":{"schemaVersion":"1.1.0","report":{"status":"published","visibility":"listed"},"company":{"slug":"synthetic"}},"fullReport":{"sha256":"a"*64}}
   context["formalArtifactHashes"]={"packageHash":sha256_canonical(context["package"]),"reportHash":context["fullReport"]["sha256"],"verifierCodeHash":"b"*64}
   rec={"schemaVersion":"1.1.0","mode":"FORMAL_INDEPENDENT_REVIEW_AUTHORIZED","jobId":"synthetic-job","slug":"synthetic","packageHash":sha256_canonical(context["package"]),"reportHash":context["fullReport"]["sha256"],"reviewContextHash":sha256_canonical(context),"verifierCodeHash":"b"*64,"approvedPlanHash":"c"*64,"extractorCodeManifestHash":sha(canonical(code)),"extractorCodeFiles":code}
   expected={k:v for k,v in rec.items() if k not in ("schemaVersion","mode","extractorCodeFiles")}
   self.assertTrue(verify_formal_approval_record(rec,trusted_expected=expected,context=context,trusted_worker_root=root,required_closure_paths=list(code)))
   for mutate in (lambda r:r.update(mode="PREVIEW_ONLY"),lambda r:r.update(jobId="other"),lambda r:r.update(packageHash="d"*64),lambda r:r.update(reportHash="d"*64),lambda r:r.update(reviewContextHash="d"*64),lambda r:r.update(verifierCodeHash="d"*64),lambda r:r["extractorCodeFiles"].pop(str(paths[0]))):
    bad=deepcopy(rec);mutate(bad)
    with self.assertRaises(ValueError):verify_formal_approval_record(bad,trusted_expected=expected,context=context,trusted_worker_root=root,required_closure_paths=list(code))
   paths[0].write_text("# changed\n",encoding="utf-8")
   with self.assertRaises(ValueError):verify_formal_approval_record(rec,trusted_expected=expected,context=context,trusted_worker_root=root,required_closure_paths=list(code))
   with self.assertRaisesRegex(ValueError,"FEATURE_OFF"):load_formal_controller_approval(root,trusted_expected=expected,context=context,trusted_worker_root=root,required_closure_paths=list(code))
