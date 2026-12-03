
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
