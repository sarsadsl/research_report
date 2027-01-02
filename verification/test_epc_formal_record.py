import unittest,copy
from .epc_formal_record import run_formal_epc_review,revalidate_epc_formal_review,build_formal_review_record,checked_formal_artifact_hashes

class EpcFormalRecordTests(unittest.TestCase):
 def test_feature_off_before_model_and_final_record(self):
  with self.assertRaisesRegex(ValueError,"FEATURE_OFF"):run_formal_epc_review({},[],None,{},max_new_calls=1)
  with self.assertRaisesRegex(ValueError,"FEATURE_OFF"):revalidate_epc_formal_review({},[],None,{})
  with self.assertRaisesRegex(ValueError,"FEATURE_OFF"):build_formal_review_record({},None,{"ok":True})

 def test_exact_reader_artifact_binding(self):
  fields=("packageHash","manifestHash","profileHash","sourceHash","reportHash","policyHash","verifierCodeHash","evidenceHash","recomputeHash","checksHash")
  a={k:format(i+1,"064x") for i,k in enumerate(fields)}
  r={"packageHash":a["packageHash"]};c={"formalArtifactHashes":a,"fullReport":{"sha256":a["reportHash"]}}
  self.assertEqual(checked_formal_artifact_hashes(c,r),a)
  reader="a"*64;c["fullReport"]["readerProfileHash"]=reader;a["readerProfileHash"]=reader
  self.assertEqual(checked_formal_artifact_hashes(c,r),a)
  for new in (None,"b"*64):
   bad=copy.deepcopy(c)
   if new is None:bad["formalArtifactHashes"].pop("readerProfileHash")
   else:bad["formalArtifactHashes"]["readerProfileHash"]=new
   with self.assertRaisesRegex(ValueError,"READER_PROFILE_BINDING"):checked_formal_artifact_hashes(bad,r)
  bad=copy.deepcopy(c);bad["formalArtifactHashes"]["unexpected"]="c"*64
  with self.assertRaisesRegex(ValueError,"TRUSTED_ARTIFACT_HASHES"):checked_formal_artifact_hashes(bad,r)
  bad=copy.deepcopy(c);bad["fullReport"].pop("readerProfileHash")
  with self.assertRaisesRegex(ValueError,"TRUSTED_ARTIFACT_HASHES"):checked_formal_artifact_hashes(bad,r)

 def test_budget_stop_is_not_model_execution(self):
  from .epc_formal_record import formal_model_invoked
  self.assertFalse(formal_model_invoked({"plannedBatches":214,"completedBatches":0,"unattemptedBatches":213,"incompleteBatches":214,"newTransportCalls":0}))
  self.assertFalse(formal_model_invoked({}))
  self.assertTrue(formal_model_invoked({"newTransportCalls":1,"completedBatches":0}))
  self.assertTrue(formal_model_invoked({"newTransportCalls":0,"completedBatches":1,"replayedExactBatches":1}))
