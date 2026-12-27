
import unittest
from .recompute import recompute_cagr_checks,recompute_pe_valuation_checks


class TestPublicOnlyRecompute(unittest.TestCase):
    def setUp(self):
        self.pkg={
            "company":{"slug":"test-1234"},
            "dashboard":{"forecastScenario":"public-disclosures-only","headlineForecastYears":[],"cagrCards":[]},
            "forecasts":[],
            "sources":[{"id":"official","evidenceClass":"official"}],
            "earningsQuality":{"valuation":{"epsBasis":"not_applicable","doubleCountChecked":True,
                                           "notes":"No target price or forecast is asserted."}},
        }
    def test_inapplicable_only_for_no_forecasts_no_valuation(self):
        c=recompute_cagr_checks(self.pkg)[0]
        v=recompute_pe_valuation_checks(self.pkg)[0]
        self.assertEqual(c["id"],"cagr.public_actuals_only.not_applicable")
        self.assertEqual(v["id"],"valuation.public_actuals_only.not_applicable")
        self.assertEqual((c["status"],v["status"]),("PASS","PASS"))
    def test_flag_cannot_suppress_claimed_forecasts(self):
        self.pkg["forecasts"]=[{"fiscalYear":2027,"eps":12}]
        self.assertEqual(recompute_cagr_checks(self.pkg)[0]["status"],"NOT_VERIFIED")
        self.assertEqual(recompute_pe_valuation_checks(self.pkg)[0]["status"],"NOT_VERIFIED")
    def test_flag_cannot_suppress_claimed_valuation_or_private_source(self):
        self.pkg["sources"][0]["evidenceClass"]="market_consensus"
        self.assertEqual(recompute_cagr_checks(self.pkg)[0]["status"],"NOT_VERIFIED")

class TestPrimaryContinuesAfterBatchFailure(unittest.TestCase):
    def test_later_batches_run_even_when_first_batch_stays_unavailable(self):
        self._exercise(recover=False)

    def test_single_retry_recovers_without_losing_the_incident(self):
        self._exercise(recover=True)

    def test_bounded_backoff_can_recover_three_transport_failures(self):
        self._exercise(recover=True, attempts_limit=4, fail_first=3)

    def _exercise(self, *, recover, attempts_limit=2, fail_first=1):
        import json
        import subprocess
        from pathlib import Path
        from types import SimpleNamespace
        from unittest.mock import patch
        from .codex_review import run_codex_review
        from .gemini_review import sha256_text

        scope = {"sectionIds": [], "sourceIds": [], "collections": []}
        batches = [SimpleNamespace(batch_id=f"batch-{i:03}", batch_index=i,
                    total_batches=2, scope=scope, prompt=f"TEST-BATCH-{i}")
                   for i in (1, 2)]
        attempts = []
        def runner(args, **kwargs):
            if "--version" in args:
                return subprocess.CompletedProcess(args, 0, "codex-cli 1", "")
            idx = int(kwargs["input"][-1])
            attempts.append(idx)
            if idx == 1 and (not recover or attempts.count(1) <= fail_first):
                return subprocess.CompletedProcess(args, 1, "", "HTTP 503 arbitrary-plaintext")
            path = Path(args[args.index("--output-last-message")+1])
            path.write_text(json.dumps({"schemaVersion":"1.0.0", "batchId":f"batch-{idx:03}",
                            "reviewedScope":scope, "summary":"complete", "findings":[]}), encoding="utf-8")
            return subprocess.CompletedProcess(args, 0, "", "model: gpt-6-luna\nreasoning effort: max\n")

        with patch("verification.codex_review.split_review_context_into_batches", return_value=batches):
            result = run_codex_review({}, runner=runner, model="gpt-6-luna", primary=True,
                                      primary_transport_attempts=attempts_limit)
        self.assertEqual(attempts, [1] * (fail_first + 1 if recover else attempts_limit) + [2])
        self.assertEqual(result.status, "PASS" if recover else "BLOCKED")
        self.assertEqual(result.summary["completedBatches"], 2 if recover else 1)
        self.assertIn("attempt-1:CODEX_CLI_FAILED:exit=1:upstream", result.batches[0].errors)
        self.assertNotIn("arbitrary-plaintext", str(result.batches[0].to_dict()))
        self.assertEqual(result.batches[1].wrapper_status, "CODEX_SUCCESS")
