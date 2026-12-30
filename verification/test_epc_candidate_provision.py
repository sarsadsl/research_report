import copy,unittest
from .epc_candidate_provision import provision_formal_candidate,render_provisioned_private_candidate,promote_formal_candidate_to_review_path
from .epc_render_ledger import load_epc_render_authorization
from .hashing import sha256_canonical

class CandidateProvisionTests(unittest.TestCase):
 def test_exact_immutable_projection_and_off(self):
  p={"schemaVersion":"1.1.0","packageVersion":"draft","asOfDate":"2026-01-01","company":{"slug":"synthetic"},"report":{"status":"draft","visibility":"unlisted","id":"old","version":"draft"},"actuals":[{"x":1}],"sources":[{"id":"official"}]}
  issuance={"slug":"synthetic","draftPackageHash":sha256_canonical(p),"reportVersion":"1.1.0","packageVersion":"1.1.0","previousReportVersion":"1.0.0","reportId":"new","publishedAt":"2026-01-02","expectedRenderedPages":2}
  m={"reportVersion":"draft"};profiles={"profiles":{"full-research":{"expectedPages":1}}}
  c=provision_formal_candidate(p,m,profiles,issuance,strict_validator=lambda x:[])
  self.assertEqual(c["package"]["actuals"],p["actuals"]);self.assertEqual(c["package"]["sources"],p["sources"]);self.assertEqual(p["report"]["status"],"draft");self.assertEqual(c["package"]["report"]["visibility"],"listed");self.assertFalse(c["publicationAllowed"])
  for k,v in (("draftPackageHash","wrong"),("slug","wrong"),("reportVersion","1.0.0"),("publishedAt","2025-12-31"),("reportId","old"),("expectedRenderedPages",0)):
   with self.assertRaises(ValueError):provision_formal_candidate(p,m,profiles,{**issuance,k:v},strict_validator=lambda x:[])
  with self.assertRaisesRegex(ValueError,"FEATURE_OFF"):render_provisioned_private_candidate(None,None,None)
  with self.assertRaisesRegex(ValueError,"FEATURE_OFF"):promote_formal_candidate_to_review_path(None,None,None,None)
  with self.assertRaisesRegex(ValueError,"FEATURE_OFF"):load_epc_render_authorization(None,job_id="",target="",run_id="",task_hash="",task_identity="",release_base_commit="",verifier_code_hash="",isolated_root="")
