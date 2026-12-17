"""Affiliate/source changes must not make stale or unsupported estimates publishable."""
import copy
from decimal import Decimal as D
import unittest
from unittest.mock import patch

from verification.delta_broker_derived import check_delta_broker

class DeltaBrokerTest(unittest.TestCase):
    def setUp(self):
        self.input = [(D("44.71"),D("73.51")),(D("44.2"),D("76.1")),
                      (D("38.40"),D("56.38")),(D("41.54"),D("64.07"))]
        self.pkg={
            "company":{"slug":"delta-2308","ticker":"2308"}, "asOfDate":"2026-12-17","forecasts":[],
            "earningsQuality":{"valuation":{"epsBasis":"not_applicable"}},
            "dashboard":{"cagrCards":[],"anonymousBrokerEps":{"asOf":"2026-05-04","rows":[
                {"group":"domestic","fiscalYear":2026,"sampleCount":4,"median":42.87},
                {"group":"domestic","fiscalYear":2027,"sampleCount":4,"median":68.79}]},
                "brokerDerived":{"currency":"TWD","group":"domestic","cutoff":"2026-05-04",
                    "limitations":"歷史 4 家內資，不代表目前共識，不是目標價",
                    "cagr":{"startYear":2026,"endYear":2027,"years":1,"sampleCount":4,"baseEps":42.87,"endEps":68.79,"percent":60.46},
                    "valuation":{"fiscalYear":2027,"sampleCount":4,"referenceMonth":"2026-05","referenceSampleCount":2,
                                 "purpose":"sensitivity_not_target","eps":68.79,"rows":[
                                     {"multiple":35,"impliedPrice":2407.65},{"multiple":37.5,"impliedPrice":2579.63},{"multiple":40,"impliedPrice":2751.6}]}}}}
    def check(self, pkg):
        with patch("verification.delta_broker_derived.inputs",return_value=self.input):
            return check_delta_broker(pkg,"unused","candidate",lambda **kw:kw)
    def test_complete_historical_checks(self):
        rows=self.check(self.pkg)
        self.assertEqual([x["status"] for x in rows],["PASS"]*5)
    def test_wrong_prices_or_scope_fail(self):
        p=copy.deepcopy(self.pkg)
        p["dashboard"]["brokerDerived"]["valuation"]["rows"][1]["impliedPrice"]=2600
        self.assertIn("BLOCKED",[x["status"] for x in self.check(p)])
        p=copy.deepcopy(self.pkg)
        p["dashboard"]["brokerDerived"]["cutoff"]="2026-12-17"
        self.assertEqual(["BLOCKED"],[x["status"] for x in self.check(p)])
    def test_missing_raw_files_do_not_pass(self):
        with patch("verification.delta_broker_derived.inputs",side_effect=OSError):
            rows=check_delta_broker(self.pkg,"unused","candidate",lambda **kw:kw)
        self.assertEqual(["NOT_VERIFIED","NOT_VERIFIED"],[x["status"] for x in rows])
