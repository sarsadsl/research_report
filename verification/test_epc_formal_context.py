import unittest
from .epc_formal_context import prepare_formal_context,run_from_existing_epc_job

class EpcFormalContextTests(unittest.TestCase):
 def test_production_context_and_controller_feature_off_before_any_io(self):
  with self.assertRaisesRegex(ValueError,"FEATURE_OFF"):prepare_formal_context("synthetic",None,{},None)
  with self.assertRaisesRegex(ValueError,"FEATURE_OFF"):run_from_existing_epc_job(slug="synthetic",root=None,state_root=None,broker_root=None,trusted_job_identity={},trusted_worker_root=None,required_closure_paths=[],max_new_calls=1)
