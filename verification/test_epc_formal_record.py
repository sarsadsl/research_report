import unittest
from .epc_formal_record import run_formal_epc_review,revalidate_epc_formal_review,build_formal_review_record

class EpcFormalRecordTests(unittest.TestCase):
 def test_feature_off_before_model_and_final_record(self):
  with self.assertRaisesRegex(ValueError,"FEATURE_OFF"):run_formal_epc_review({},[],None,{},max_new_calls=1)
  with self.assertRaisesRegex(ValueError,"FEATURE_OFF"):revalidate_epc_formal_review({},[],None,{})
  with self.assertRaisesRegex(ValueError,"FEATURE_OFF"):build_formal_review_record({},None,{"ok":True})
