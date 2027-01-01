import unittest,json,copy,tempfile
from pathlib import Path
from .epc_reader_context import bind_reader_report,PROFILE
from .hashing import sha256_bytes,sha256_canonical
from .epc_formal_approval import verify_formal_approval_record
from .epc_review_plan import canonical,sha

class ReaderContextTests(unittest.TestCase):
 def fixture(self):
  p={"schemaVersion":"1.1.0","company":{"slug":"synthetic"},"report":{"version":"synthetic","status":"draft"},"sources":[{"id":"s","url":"https://mopsov.twse.com.tw/"}],"claims":[{"id":"c","text":"synthetic claim"}],"dashboard":{"brokerEpsSensitivity":{"eps":[1,2,3],"multiples":[10,20,30]}}}
  h="a"*64;secs=[{"id":f"s{i}","title":f"Section {i}","chartIds":[],"sourceIds":["s"],"claimIds":["c"],"fields":["claims"]} for i in range(1,15)]
  payload={"schemaVersion":"1.1.0","profileName":PROFILE,"packageHash":sha256_canonical(p),"company":p["company"],"report":p["report"],"profile":{"profileHash":h,"expectedPages":14,"viewportMode":"responsive-logical-sections"},"sections":secs,"chartManifest":[],"publicSourceIds":["s"],"publicClaimIds":["c"],"matrixCells":[{"value":f"{a*b:.2f}"} for a in [1,2,3] for b in [10,20,30]]}
  def html(pl):return ('<nav>'+''.join(f'<a href="#s{i}">Section {i}</a>' for i in range(1,15))+'</nav>'+''.join(f'<section class="chapter page" id="s{i}"><h2>Section {i}</h2>'+(''.join(f'<div class="matrix-cell" data-value="{a*b:.2f}"></div>' for a in [1,2,3] for b in [10,20,30]) if i==11 else '')+('<article data-public-source-id="s"><a href="https://mopsov.twse.com.tw/">source</a></article><article data-claim-id="c"><p>synthetic claim</p></article>' if i==14 else '')+'</section>' for i in range(1,15))+'<script id="research-report-payload">'+json.dumps(pl)+'</script>').encode()
  return p,h,payload,html
 def test_binding_and_negative_dom(self):
  p,h,v,f=self.fixture();raw=f(v);sections,proof=bind_reader_report(p,raw,expected_reader_profile_hash=h,expected_report_hash=sha256_bytes(raw));self.assertEqual(len(sections),14);self.assertEqual(proof['readerProfileHash'],h)
  for replacement in [(b'class="chapter page" id="s3"',b'class="chapter page" id="s0"'),(b'synthetic claim</p>',b'changed claim</p>'),(b'data-value="10.00"',b'data-value="11.00"'),(b'href="https://mopsov.twse.com.tw/"',b'href="https://other.example/"')]:
   bad=raw.replace(*replacement,1)
   with self.assertRaises(ValueError):bind_reader_report(p,bad,expected_reader_profile_hash=h,expected_report_hash=sha256_bytes(bad))
  with self.assertRaises(ValueError):bind_reader_report(p,raw,expected_reader_profile_hash="b"*64,expected_report_hash=sha256_bytes(raw))
  with self.assertRaises(ValueError):bind_reader_report(p,raw,expected_reader_profile_hash=h,expected_report_hash="b"*64)
  bad=copy.deepcopy(v);bad["profileName"]="full-research"
  with self.assertRaises(ValueError):bind_reader_report(p,f(bad),expected_reader_profile_hash=h,expected_report_hash=sha256_bytes(f(bad)))
 def test_cleanroom_reader_requires_fundamental_signals(self):
  p,h,pl,f=self.fixture()
  p["industryProfiles"]=[{"profileId":"cleanroom_epc","role":"primary"}]
  pl["packageHash"]=sha256_canonical(p);raw=f(pl)
  with self.assertRaisesRegex(ValueError,"EPC_SIGNAL_MISSING_OR_VERSION"):
   bind_reader_report(p,raw,expected_reader_profile_hash=h,expected_report_hash=sha256_bytes(raw))
 def test_old_formal_receipt_cannot_bind_new_profile(self):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d).resolve();files=[root/'x.py',root/'y.py'];[x.write_text('synthetic') for x in files];code={str(x):sha(x.read_bytes()) for x in files};pkg={"schemaVersion":"1.1.0","report":{"status":"published","visibility":"listed"},"company":{"slug":"synthetic"}};ctx={"package":pkg,"fullReport":{"sha256":"a"*64,"readerProfileHash":"b"*64,"readerScopeHash":"c"*64},"formalArtifactHashes":{"packageHash":sha256_canonical(pkg),"reportHash":"a"*64,"verifierCodeHash":"d"*64,"readerProfileHash":"b"*64}};rec={"schemaVersion":"1.1.0","mode":"FORMAL_INDEPENDENT_REVIEW_AUTHORIZED","jobId":"j","slug":"synthetic","packageHash":sha256_canonical(pkg),"reportHash":"a"*64,"reviewContextHash":sha256_canonical(ctx),"verifierCodeHash":"d"*64,"approvedPlanHash":"e"*64,"extractorCodeManifestHash":sha(canonical(code)),"extractorCodeFiles":code,"readerProfileHash":"b"*64};expected=dict(rec)
   self.assertTrue(verify_formal_approval_record(rec,trusted_expected=expected,context=ctx,trusted_worker_root=root,required_closure_paths=list(code)))
   for bad in ({k:v for k,v in rec.items() if k!="readerProfileHash"},{**rec,"readerProfileHash":"f"*64},{**rec,"reportHash":"f"*64}):
    with self.assertRaises(ValueError):verify_formal_approval_record(bad,trusted_expected=expected,context=ctx,trusted_worker_root=root,required_closure_paths=list(code))

 def test_exact_batch_scope_reconstructs_and_rejects_omissions(self):
  from types import SimpleNamespace
  from .epc_reader_context import assert_reader_batch_coverage
  p,h,v,f=self.fixture();raw=f(v);sections,_=bind_reader_report(p,raw,expected_reader_profile_hash=h,expected_report_hash=sha256_bytes(raw))
  sections[0]["readerCharts"]=[{"id":"chart","sourceIds":["s"],"rows":[{"value":1}]}]
  payload={"reportSections":copy.deepcopy(sections),"packageSlice":{"claims":copy.deepcopy(p["claims"])}}
  self.assertIsNone(assert_reader_batch_coverage(sections,p["claims"],[SimpleNamespace(context_payload=payload)]))
  for mutate in (lambda x:x["reportSections"].pop(),lambda x:x["reportSections"][0]["readerCharts"].clear(),lambda x:x["reportSections"][0]["sourceIds"].clear(),lambda x:x["reportSections"][0]["claimIds"].clear(),lambda x:x["reportSections"][0].update(renderedText="changed"),lambda x:x["packageSlice"]["claims"].clear(),lambda x:x["packageSlice"]["claims"][0].update(text="changed")):
   bad=copy.deepcopy(payload);mutate(bad)
   with self.assertRaises(ValueError):assert_reader_batch_coverage(sections,p["claims"],[SimpleNamespace(context_payload=bad)])

 def test_reader_code_closure_is_explicit_separate_from_v1(self):
  from .hashing import compute_verifier_code_hash,EPC_READER_CODE_FILES,VERIFIER_CODE_FILES
  root=Path(__file__).resolve().parent.parent
  self.assertNotEqual(compute_verifier_code_hash(root),compute_verifier_code_hash(root,epc_reader=True))
  self.assertTrue({"verification/epc_reader_context.py","scripts/epc-reader-renderer.mjs","scripts/epc-reader.css","scripts/epc-reader-qc.mjs","verification/epc_formal_context.py","verification/epc_formal_record.py"}<=set(EPC_READER_CODE_FILES))
  self.assertNotIn("verification/epc_reader_context.py",VERIFIER_CODE_FILES)
