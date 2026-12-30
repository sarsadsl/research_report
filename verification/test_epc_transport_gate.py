import unittest
from .codex_review import run_codex_review
from .epc_transport_gate import prepare_formal_epc_transport,authenticated_epc_specs
from .epc_signer_binding import assert_epc_after_final_replay

class EpcTransportGateTests(unittest.TestCase):
    def test_hard_feature_off_before_external_transport(self):
        def forbidden(*args,**kwargs):self.fail("External transport was invoked on feature-off")
        for p in (None,{"status":"RAW_REPLAY_AND_PROMPT_PLAN_VERIFIED_NOT_MODEL_REVIEWED"}):
            r=run_codex_review({"package":{"schemaVersion":"1.1.0"}},primary=True,runner=forbidden,epc_prepared=p)
            self.assertEqual(r.status,"BLOCKED");self.assertEqual(r.summary["errorCode"],"EPC_TRANSPORT_GATE_BLOCKED")
            self.assertEqual(r.summary["totalBatches"],0)
        r=run_codex_review({"package":{"schemaVersion":"1.0.0"}},primary=True,runner=forbidden,epc_prepared={})
        self.assertEqual(r.summary["errorCode"],"EPC_TRANSPORT_GATE_BLOCKED")
        with self.assertRaisesRegex(ValueError,"FEATURE_OFF"):prepare_formal_epc_transport({},[],None,{})
        with self.assertRaisesRegex(ValueError,"FEATURE_OFF"):authenticated_epc_specs({},None,primary=True,checkpoint_dir=None)
        with self.assertRaisesRegex(ValueError,"DISABLED"):assert_epc_after_final_replay({}, {}, {}, enabled=True)

    def test_real_primary_and_signer_replay_entrypoint_blocks_draft(self):
        import tempfile,json
        from pathlib import Path
        from .codex_primary import run_public_codex_primary,revalidate_final_review
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);slug="synthetic-epc";candidate=root/"research"/slug;candidate.mkdir(parents=True)
            (candidate/"research-package.json").write_text(json.dumps({"schemaVersion":"1.1.0","report":{"status":"draft"}}),encoding="utf-8")
            code,status=run_public_codex_primary(slug,root=root,runner=lambda *a,**k:self.fail("model/inference called"))
            self.assertNotEqual(code,0);self.assertEqual(status["reason"],"EPC_PRIMARY_FEATURE_OFF");self.assertIs(status["modelInvoked"],False)
            with self.assertRaisesRegex(ValueError,"EPC_SIGNER_REPLAY_FEATURE_OFF"):revalidate_final_review(slug,root=root,review_path="fake.json")
