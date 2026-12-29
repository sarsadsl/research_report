import copy,unittest
from verification.canonical_prior import (validate_micron_cash_locator_revision,MICRON_CASH_BALANCE_LOCATOR_OLD,
    MICRON_CASH_BALANCE_LOCATOR_NEW,MICRON_REMARKS_SHA)

class MicronCashLocatorRevisionTests(unittest.TestCase):
    def fixture(self):
        # Synthetic shape and public official source pins only.
        p={"company":{"slug":"mu","ticker":"MU","market":"NASDAQ"},
           "dashboard":{"usFiscalResearch":{"scope":"US-GAAP-fiscal-quarters",
             "issuerFacts":{"period":"2027Q1","currency":"USD","amountScale":"million",
             "locators":{"cashBalance":MICRON_CASH_BALANCE_LOCATOR_OLD},
             "balance":{"cash":62493},"cashFlow":{"cashFromOperations":48248}},
             "sourceIds":["micron-fy27q1-issuer","micron-fy27q1-remarks"]}},
           "sources":[{"id":"micron-fy27q1-issuer","evidenceClass":"official","publishedDate":"2026-12-17",
            "url":"https://investors.micron.com/news/press-release/2026/Micron-Technology-Inc--Reports-Record-Results-for-the-First-Quarter-of-Fiscal-2027/default.aspx",
            "notes":"Original SHA-256 1f811f2a246899eb6a9a7fc2d0f60391a08db22b806f681b33f73e516d43e52e"},
            {"id":"micron-fy27q1-remarks","evidenceClass":"official","publishedDate":"2026-12-17",
            "url":"https://s25.q4cdn.com/621799436/files/doc_financials/2027/q1/Q1FY27-Prepared-Remarks.pdf",
            "notes":"Original SHA-256 "+MICRON_REMARKS_SHA}]}
        c=copy.deepcopy(p);c["dashboard"]["usFiscalResearch"]["issuerFacts"]["locators"]["cashBalance"]=MICRON_CASH_BALANCE_LOCATOR_NEW
        return p,c

    def test_exact_source_locator_only(self):
        p,c=self.fixture();a,b=validate_micron_cash_locator_revision(p,c);self.assertNotEqual(a,b)

    def test_changed_amount_source_or_locator_rejected(self):
        for path in ("numeric","source","wrong_locator","wrong_issuer"):
            p,c=self.fixture()
            if path=="numeric":c["dashboard"]["usFiscalResearch"]["issuerFacts"]["balance"]["cash"]+=1
            elif path=="source":p["sources"][1]["notes"]="wrong"
            elif path=="wrong_locator":c["dashboard"]["usFiscalResearch"]["issuerFacts"]["locators"]["cashBalance"]="p8 only"
            else:p["company"]["ticker"]="OTHER"
            with self.subTest(path=path),self.assertRaises(ValueError):
                validate_micron_cash_locator_revision(p,c)
